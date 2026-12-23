/** @odoo-module **/
import { Component, onWillStart, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";
import { useOwnedDialogs, useService } from "@web/core/utils/hooks";
import { x2ManyField, X2ManyField } from "@web/views/fields/x2many/x2many_field";
import { SelectCreateDialog } from "@web/views/view_dialogs/select_create_dialog";

class GuestDialog extends Component {
    static template = "quanly_datn.CouncilGuest";
    static components = { Dialog };
    static props = { close: Function, onSelect: Function, draft: { type: Object, optional: true } };

    setup() {
        const orm = useService("orm");
        this.state = useState({
            create: Boolean(this.props.draft), id: "", busy: false,
            profile: { ma_dn: "", ho_ten: "", don_vi: "", email: "", mat_khau: "", ...this.props.draft },
        });
        onWillStart(async () => {
            this.guests = await orm.searchRead("quanly.doanhnghiep", [["user_id.active", "=", true]],
                ["ho_ten", "don_vi", "ma_dn"], { order: "ho_ten,ma_dn" });
            if (!this.guests.length) {
                this.state.create = true;
            }
        });
    }

    async submit() {
        if (this.state.busy) {
            return;
        }
        this.state.busy = true;
        try {
            await this.props.onSelect(this.state.create ? { ...this.state.profile } : Number(this.state.id));
            this.props.close();
        } finally {
            this.state.busy = false;
        }
    }
}

// Keep the changes in the form's one2many, including on a brand new council.
// Discarding the form must also discard any pending enterprise account.
export class CouncilMembers extends Component {
    static template = "quanly_datn.CouncilMembers";
    static props = X2ManyField.props;

    setup() {
        this.dialog = useOwnedDialogs();
        this.notification = useService("notification");
        this.state = useState({ busy: false });
    }

    get list() {
        return this.props.record.data[this.props.name];
    }

    get members() {
        return this.list.records;
    }

    get guest() {
        return this.members.find(m => m.data.doanh_nghiep_id || m.data.guest_invitation);
    }

    get capacity() {
        return 5 - this.members.length;
    }

    hasRole(role) {
        return this.members.some(m => m.data.vai_tro === role);
    }

    get hint() {
        const count = this.members.length;
        if (count < 3) {
            return "Chọn 3 hoặc 5 thành viên, gồm 1 Chủ tịch và 1 Thư ký.";
        }
        if (count === 4) {
            return "Thêm hoặc bỏ 1 người để hội đồng có 3 hoặc 5 thành viên.";
        }
        if (!this.hasRole("chu_tich") || !this.hasRole("thu_ky")) {
            return "Chọn Chủ tịch và Thư ký trong số giảng viên của trường.";
        }
        return "Đã đủ thành viên và vai trò.";
    }

    get ready() {
        return [3, 5].includes(this.members.length) && this.hasRole("chu_tich") && this.hasRole("thu_ky");
    }

    nameOf(member) {
        const d = member.data;
        if (d.guest_invitation) {
            return d.guest_invitation.ho_ten + " · " + d.guest_invitation.don_vi;
        }
        return d.giang_vien_id?.[1] || d.doanh_nghiep_id?.[1] || "";
    }

    async append(rows) {
        if (this.props.readonly || this.state.busy) {
            return;
        }
        if (rows.length > this.capacity) {
            this.notification.add("Hội đồng còn " + this.capacity + " chỗ. Vui lòng chọn lại.", { type: "warning" });
            return;
        }
        this.state.busy = true;
        try {
            for (const context of rows) {
                await this.list.addNewRecord({
                    mode: "readonly", position: "bottom",
                    context: { default_vai_tro: "uy_vien", ...context },
                });
            }
        } finally {
            this.state.busy = false;
        }
    }

    pickTeachers() {
        const excluded = this.members.map(m => m.data.giang_vien_id?.[0]);
        for (const topic of this.props.record.data.de_tai_ids.records) {
            excluded.push(topic.data.giang_vien_huong_dan_id?.[0]);
        }
        this.dialog(SelectCreateDialog, {
            resModel: "quanly.giangvien",
            title: "Chọn giảng viên vào hội đồng · Còn " + this.capacity + " chỗ",
            domain: [["user_id.active", "=", true], ["id", "not in", excluded.filter(Boolean)]],
            noCreate: true, multiSelect: true,
            context: { create: false, edit: false, delete: false, list_view_ref: "quanly_datn.view_council_teacher_picker" },
            onSelected: ids => this.append(ids.map(id => ({ default_giang_vien_id: id }))),
        });
    }

    toggleGuest(event) {
        // The checkbox represents actual members, even if the dialog is cancelled.
        event.target.checked = Boolean(this.guest);
        if (this.guest) {
            return this.list.delete(this.guest);
        }
        this.editGuest();
    }

    editGuest() {
        const pending = this.guest;
        this.dialog(GuestDialog, {
            draft: pending?.data.guest_invitation || undefined,
            onSelect: async value => {
                if (pending && typeof value === "object") {
                    await pending.update({ guest_invitation: value });
                    return;
                }
                if (pending) {
                    await this.list.delete(pending);
                }
                await this.append([typeof value === "number"
                    ? { default_doanh_nghiep_id: value }
                    : { default_guest_invitation: value }]);
            },
        });
    }

    changeRole(member, event) {
        return member.update({ vai_tro: event.target.value });
    }
}

registry.category("fields").add("datn_council_members", {
    ...x2ManyField, component: CouncilMembers, supportedTypes: ["one2many"],
});
