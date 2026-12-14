/** @odoo-module **/
import { Component, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { SelectCreateDialog } from "@web/views/view_dialogs/select_create_dialog";

export class ImportStudentsDialog extends Component {
    static template = "quanly_datn.ImportStudentsDialog";
    static components = { Dialog };
    static props = {
        batchId: Number, batchName: String, initialPassword: String,
        close: Function, onImported: Function,
    };

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            busy: false, file: "", filename: "", sheet: "",
            password: this.props.initialPassword, preview: null, result: null, error: "",
        });
    }

    resetPreview() {
        this.state.preview = null;
        this.state.error = "";
    }

    async chooseFile(event) {
        if (this.state.busy || this.state.result) return;
        this.resetPreview();
        this.state.file = "";
        this.state.filename = "";
        const file = event.target.files[0];
        if (!file) return;
        if (file.size > 5 * 1024 * 1024 || !/\.(xlsx|xls)$/i.test(file.name)) {
            this.state.error = "Chọn file .xlsx hoặc .xls không quá 5 MB.";
            return;
        }
        this.state.busy = true;
        try {
            const contents = await new Promise((resolve, reject) => {
                const reader = new FileReader();
                reader.onload = () => resolve(String(reader.result).split(",", 2)[1]);
                reader.onerror = () => reject(new Error("Không đọc được file. Hãy chọn lại."));
                reader.readAsDataURL(file);
            });
            this.state.file = contents;
            this.state.filename = file.name;
        } catch (error) {
            this.state.error = error.message;
        } finally {
            this.state.busy = false;
        }
    }

    changeSheet(event) {
        this.state.sheet = event.target.value;
        this.resetPreview();
    }

    async preview() {
        if (this.state.busy || !this.state.file || this.state.result) return;
        this.state.busy = true;
        this.resetPreview();
        try {
            this.state.preview = await this.orm.call("quanly.dotdoan", "preview_students", [
                [this.props.batchId], this.state.file, this.state.filename, this.state.sheet,
            ]);
        } catch (error) {
            this.state.error = error.data?.message || error.message;
        } finally {
            this.state.busy = false;
        }
    }

    async confirm() {
        if (this.state.busy || this.state.result || !this.state.preview || this.state.preview.counts.loi) return;
        if (this.state.password.trim().length < 8) {
            this.state.error = "Mật khẩu ban đầu cần ít nhất 8 ký tự.";
            return;
        }
        this.state.busy = true;
        this.state.error = "";
        try {
            this.state.result = await this.orm.call("quanly.dotdoan", "import_students", [
                [this.props.batchId], this.state.file, this.state.filename, this.state.sheet,
                this.state.preview.digest, this.state.password,
            ]);
            this.props.onImported();
        } catch (error) {
            this.state.error = error.data?.message || error.message;
            // A failed or stale confirmation always requires a fresh preview.
            this.state.preview = null;
        } finally {
            this.state.busy = false;
        }
    }

    statusLabel(status) {
        return { moi: "Tạo tài khoản mới", co_san: "Dùng tài khoản đã có",
            bo_qua: "Đã có trong đợt", loi: "Cần sửa" }[status];
    }
}

registry.category("actions").add("quanly_datn.import_students", (env, action) => {
    let imported = false;
    env.services.dialog.add(ImportStudentsDialog, {
        ...action.params,
        onImported: () => { imported = true; },
    }, {
        onClose: () => {
            if (imported) env.services.action.doAction({ type: "ir.actions.client", tag: "reload" });
        },
    });
});

registry.category("actions").add("quanly_datn.pick_records", (env, action) => {
    const params = action.params;
    env.services.dialog.add(SelectCreateDialog, {
        resModel: params.res_model, domain: params.domain, title: params.title,
        noCreate: true, multiSelect: true,
        context: { create: false, edit: false, delete: false },
        onSelected: async (ids) => {
            const result = await env.services.orm.call(params.parent_model, params.method, [[params.parent_id], ids]);
            env.services.notification.add(result.message, { type: "success" });
            await env.services.action.doAction({ type: "ir.actions.client", tag: "reload" });
        },
    });
});
