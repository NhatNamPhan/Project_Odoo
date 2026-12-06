/** @odoo-module **/
import { Component, onMounted, onWillStart, onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

export class DatnWorkspace extends Component {
    static template = "quanly_datn.Workspace";
    static props = ["*"];
    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({ loading: true, busy: false, error: false, tab: "tasks", data: null });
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
