/** @odoo-module **/
import { patch } from "@web/core/utils/patch";
import { NavBar } from "@web/webclient/navbar/navbar";

const DATN_APP = "quanly_datn.menu_quanly_datn_root";
const HIDDEN_ITEMS = new Set([
    "SwitchCompanyMenu",
    "mail.messaging_menu",
    "mail.activity_menu",
]);

patch(NavBar.prototype, {
    get systrayItems() {
        const items = super.systrayItems;
        if (this.currentApp?.xmlid !== DATN_APP) {
            return items;
        }
        // Keep the account menu; simplify only the graduation project's navbar.
        return items.filter(({ key }) => !HIDDEN_ITEMS.has(key));
    },
});
