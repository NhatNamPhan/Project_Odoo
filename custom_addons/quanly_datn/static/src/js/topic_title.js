/** @odoo-module **/

import { onWillUnmount, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { CharField, charField } from "@web/views/fields/char/char_field";

class TopicTitle extends CharField {
    static template = "quanly_datn.TopicTitle";

    setup() {
        super.setup();
        this.orm = useService("orm");
        this.menu = useState({ titles: [], active: -1 });
        this.sequence = 0;
        onWillUnmount(() => this.cancelSearch());
    }

    cancelSearch() {
        clearTimeout(this.timer);
        this.sequence++;
    }

    closeMenu() {
        this.cancelSearch();
        this.menu.titles = [];
        this.menu.active = -1;
    }

    onBlur() {
        super.onBlur();
        this.closeMenu();
    }

    search(ev) {
        this.closeMenu();
        const { record } = this.props;
        const query = ev.target.value.trim();
        if (ev.isComposing || query.length < 2 || record.data.loai_de_tai !== "gv_de_xuat") {
            return;
        }
        const request = this.sequence;
        const batch = record.data.dot_do_an_id?.[0] || false;
        this.timer = setTimeout(async () => {
            const titles = await this.orm.call("quanly.nganhangdetai", "suggest_titles",
                [query, batch, record.resId || false]);
            if (this.sequence === request && this.input.el?.value.trim() === query) {
                this.menu.titles = titles;
            }
        }, 220);
    }

    choose(title) {
        const input = this.input.el;
        input.value = title;
        input.dispatchEvent(new Event("input", { bubbles: true }));
        input.dispatchEvent(new Event("change", { bubbles: true }));
        this.closeMenu();
        input.focus();
        input.setSelectionRange(title.length, title.length);
    }

    navigate(ev) {
        const { titles, active } = this.menu;
        if (!titles.length || ev.isComposing) return;
        if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
            const step = ev.key === "ArrowDown" ? 1 : -1;
            this.menu.active = active < 0 ? (step === 1 ? 0 : titles.length - 1) :
                (active + step + titles.length) % titles.length;
            document.getElementById(this.props.id + "_item_" + this.menu.active)
                ?.scrollIntoView({ block: "nearest" });
        } else if (ev.key === "Enter" && active >= 0) {
            this.choose(titles[active]);
        } else if (ev.key === "Escape") {
            this.closeMenu();
        } else {
            return;
        }
        ev.preventDefault();
        ev.stopPropagation();
    }
}

registry.category("fields").add("datn_topic_title", { ...charField, component: TopicTitle });
