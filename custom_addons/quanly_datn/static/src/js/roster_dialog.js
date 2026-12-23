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
        batchId: Number, batchName: String, initialPassword: String, courses: Array,
        close: Function, onImported: Function,
    };

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            busy: false, file: "", filename: "", sheet: "", course: "",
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
        if (this.state.file) {
            this.state.course = "";
            this.state.sheet = "";
        }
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
        this.state.course = "";
        this.resetPreview();
    }

    changeCourse(event) {
        this.state.course = event.target.value;
        this.resetPreview();
    }

    async preview() {
        if (this.state.busy || !this.state.file || this.state.result) return;
        this.state.busy = true;
        this.resetPreview();
        try {
            this.state.preview = await this.orm.call("quanly.dotdoan", "preview_students", [
                [this.props.batchId], this.state.file, this.state.filename, this.state.sheet, this.state.course,
            ]);
        } catch (error) {
            this.state.error = error.data?.message || error.message;
        } finally {
            this.state.busy = false;
        }
    }

    async confirm() {
        if (this.state.busy || this.state.result || !this.state.preview || this.state.preview.counts.loi) return;
        if (this.state.preview.counts.moi && !this.state.password.trim()) {
            this.state.error = "Vui lòng nhập mật khẩu cho tài khoản mới.";
            return;
        }
        this.state.busy = true;
        this.state.error = "";
        try {
            this.state.result = await this.orm.call("quanly.dotdoan", "import_students", [
                [this.props.batchId], this.state.file, this.state.filename, this.state.sheet,
                this.state.preview.digest, this.state.password, this.state.course,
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
            bo_qua: "Bỏ qua dòng trùng", loi: "Cần sửa" }[status];
    }
}

class TopicPicker extends Component {
    static template = "quanly_datn.TopicPicker";
    static components = { Dialog };
    static props = { rowId: Number, batch: String, course: String, teachers: Array,
        replacing: Boolean, close: Function };
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notify = useService("notification");
        this.state = useState({ teacher: "", choice: "", title: "",
            description: "", busy: false, error: "" });
    }
    changeTeacher(event) {
        this.state.teacher = event.target.value;
        this.state.choice = "";
        this.state.error = "";
    }
    get teacher() { return this.props.teachers.find(t => t.id === Number(this.state.teacher)); }
    get topic() { return this.teacher?.topics.find(t => t.id === Number(this.state.choice)); }
    get valid() {
        return this.teacher && (this.topic || (this.state.choice === "new" && this.teacher.canPropose &&
            this.state.title.trim() && this.state.description.trim()));
    }
    async submit() {
        if (this.state.busy || !this.valid) return;
        this.state.busy = true;
        try {
            await this.orm.call("quanly.dangky", "register_choice", [[this.props.rowId], this.teacher.id,
                this.topic?.id || false, this.state.title, this.state.description]);
            this.notify.add(this.topic ? "Đăng ký đề tài thành công." :
                "Đã gửi đề xuất và giữ một suất hướng dẫn trong lúc chờ duyệt.", { type: "success" });
            this.props.close();
            await this.action.doAction({ type: "ir.actions.client", tag: "reload" });
        } catch (error) {
            this.state.error = error.data?.message || error.message;
            this.state.busy = false;
        }
    }
}
registry.category("actions").add("quanly_datn.choose_topic", (env, action) => {
    env.services.dialog.add(TopicPicker, action.params);
});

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

class ExistingStudentsCourseDialog extends Component {
    static template = "quanly_datn.ExistingStudentsCourseDialog";
    static components = { Dialog };
    static props = { batchName: String, courses: Array, close: Function, onChoose: Function };

    choose(course) {
        this.props.close();
        this.props.onChoose(course);
    }
}

function openRecordPicker(env, params) {
    env.services.dialog.add(SelectCreateDialog, {
        resModel: params.res_model, domain: params.domain, title: params.title,
        noCreate: true, multiSelect: true,
        context: { create: false, edit: false, delete: false,
            ...(params.list_view_ref ? { list_view_ref: params.list_view_ref } : {}),
        },
        onSelected: async (ids) => {
            const result = await env.services.orm.call(params.parent_model, params.method, [[params.parent_id], ids, ...(params.course ? [params.course] : [])]);
            env.services.notification.add(result.message, { type: "success" });
            await env.services.action.doAction({ type: "ir.actions.client", tag: "reload" });
        },
    });
}

registry.category("actions").add("quanly_datn.pick_records", (env, { params }) => {
    if (!params.courses) {
        openRecordPicker(env, params);
        return;
    }
    env.services.dialog.add(ExistingStudentsCourseDialog, {
        batchName: params.title,
        courses: params.courses,
        onChoose: ({ code, label }) => openRecordPicker(env, {
            ...params, course: code, title: `Thêm sinh viên có sẵn · ${label} · ${code}`,
        }),
    });
});
