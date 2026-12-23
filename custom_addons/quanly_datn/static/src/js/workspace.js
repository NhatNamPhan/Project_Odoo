/** @odoo-module **/
import { Component, onMounted, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useSetupAction } from "@web/search/action_hook";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

export class DatnWorkspace extends Component {
    static template = "quanly_datn.Workspace";
    static props = ["*"];
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.dialog = useService("dialog");
        this.state = useState({ loading: true, busy: false, error: false, tab: this.props.state?.tab || "tasks", data: null });
        useSetupAction({ getLocalState: () => ({ tab: this.state.tab }) });
        onWillStart(() => this.load());
        onMounted(() => {
            this.refreshTimer = setInterval(() => {
                if (document.visibilityState === "visible" && !this.state.busy) this.load(true);
            }, 30000);
        });
        onWillUnmount(() => clearInterval(this.refreshTimer));
    }
    async load(silent = false) {
        if (!silent) this.state.loading = true;
        this.state.error = false;
        try {
            this.state.data = await this.orm.call("quanly.workspace", "get_overview", []);
        } catch {
            this.state.error = true;
        } finally {
            this.state.loading = false;
        }
    }
    gradeGuest(topic) {
        this.dialog.add(GuestScore, { topic, rubric: this.state.data.rubric, refresh: () => this.load() });
    }
    async open(item) {
        if (this.state.busy) return;
        this.state.busy = true;
        try {
            const action = item.method
                ? await this.orm.call(item.method.model, item.method.name, [[item.method.id]])
                : item.action;
            if (action) await this.action.doAction(action);
        } catch (error) {
            this.notification.add(error.data?.message || "Không mở được công việc. Hãy làm mới để kiểm tra trạng thái.", { type: "warning" });
        } finally {
            this.state.busy = false;
        }
    }
}
registry.category("actions").add("quanly_datn.workspace", DatnWorkspace);

class GuestScore extends Component {
    static template = "quanly_datn.GuestScore";
    static components = { Dialog };
    static props = { topic: Object, rubric: Array, refresh: Function, close: Function };
    setup() {
        this.orm = useService("orm");
        this.state = useState({ marks: {}, note: "", busy: false, error: "" });
    }
    get complete() { return this.props.rubric.every(c => this.state.marks[c.key]); }
    get total() { return Object.values(this.state.marks).reduce((s, v) => s + Number(v), 0) / 10; }
    async submit() {
        if (!this.complete || this.state.busy) return;
        this.state.busy = true;
        try {
            await this.orm.call("quanly.workspace", "grade_guest", [this.props.topic.paper, this.state.marks, this.state.note]);
            this.props.close();
            this.props.refresh();
        } catch (e) {
            this.state.busy = false;
            this.state.error = e.data?.message || e.message;
        }
    }
}

class BatchQuota extends Component {
    static template = "quanly_datn.BatchQuota";
    static props = { ...standardFieldProps };
    get data() { return this.props.record.data[this.props.name] || {}; }
}
registry.category("fields").add("datn_quota", { component: BatchQuota, supportedTypes: ["json"] });

const gradeFormat = new Intl.NumberFormat("vi-VN", { minimumFractionDigits: 1, maximumFractionDigits: 2 });
function formatGrade(value) {
    return Number.isFinite(value) ? gradeFormat.format(value) : "—";
}

class StudentGradeDialog extends Component {
    static template = "quanly_datn.StudentGradeDialog";
    static components = { Dialog };
    static props = { row: Object, batch: String, openRegistration: Function, close: Function };
    formatGrade = formatGrade;

    showRegistration() {
        this.props.close();
        return this.props.openRegistration();
    }
}

class BatchStudents extends Component {
    static template = "quanly_datn.BatchStudents";
    static props = { ...standardFieldProps };
    setup() {
        this.action = useService("action");
        this.dialog = useService("dialog");
        this.state = useState({ course: "", query: "" });
    }
    formatGrade = formatGrade;
    get closed() { return this.props.record.data.trang_thai === "ket_thuc"; }
    get rows() { return this.props.record.data[this.props.name] || []; }
    get filters() {
        const count = this.rows.filter(r => r.course === "5505141").length;
        return [["", "Tất cả", this.rows.length], ["5505141", "Cử nhân", count],
                ["5505323", "Kỹ sư", this.rows.length - count]];
    }
    get filtered() {
        const q = this.state.query.trim().toLowerCase();
        return this.rows.filter(r => (!this.state.course || r.course === this.state.course) &&
            [r.name, r.code, r.group, r.guide].some(value => String(value || "").toLowerCase().includes(q)));
    }
    open(row) {
        if (!this.closed) return this.openRegistration(row.id);
        this.dialog.add(StudentGradeDialog, {
            row, batch: this.props.record.data.ten_dot,
            openRegistration: () => this.openRegistration(row.id),
        });
    }
    openRegistration(id) {
        return this.action.doAction({ type: "ir.actions.act_window", res_model: "quanly.dangky",
            res_id: id, views: [[false, "form"]], target: "current" });
    }
}
registry.category("fields").add("datn_students", {
    component: BatchStudents,
    supportedTypes: ["json"],
});
