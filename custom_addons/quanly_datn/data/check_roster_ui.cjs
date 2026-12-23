/* Virtual DOM regression: uses Odoo's installed Owl, no browser automation. */
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { JSDOM } = require(path.resolve(process.argv[2]));
const root = path.resolve(__dirname, "..");
const dom = new JSDOM("<!doctype html><html><body></body></html>", {
    url: "http://127.0.0.1", pretendToBeVisual: true, runScripts: "outside-only",
});
const w = dom.window;
w.eval(fs.readFileSync(process.argv[3], "utf8"));
w.Component = w.owl.Component;
w.useState = w.owl.useState;
w.Dialog = class extends w.owl.Component {
    static template = w.owl.xml`<section><t t-slot="default"/><footer><t t-slot="footer"/></footer></section>`;
    static props = ["*"];
};
w.SelectCreateDialog = class {};
const actions = new Map();
const courses = w.Array.of(
    { code: "5505141", label: "Cử nhân · 10 tín chỉ" },
    { code: "5505323", label: "Kỹ sư · 12 tín chỉ" },
);
w.registry = { category: () => ({ add: (name, action) => actions.set(name, action) }) };
let previewError = false;
let invalidRows = false;
const calls = [];
const services = { orm: { async call(model, method, args) {
    calls.push({ model, method, args });
    await new Promise(resolve => setTimeout(resolve, 10));
    if (method === "preview_students") {
        if (previewError) throw { data: { message: "Không có quyền import" } };
        return { rows: [{ dong_excel: 2, ma_sv: "001", ho_ten: "<img src=x onerror=alert(1)>",
            email: "001@sv.ute.udn.vn", ngay_sinh: "2004-12-11", lop_excel: "22T3",
            ket_qua: invalidRows ? "loi" : "moi", ghi_chu: invalidRows ? "Thiếu ngày sinh" : "" }],
            counts: { moi: invalidRows ? 0 : 1, co_san: 0, bo_qua: 0, loi: invalidRows ? 1 : 0 },
            digest: "server-digest", message: "Kiểm tra trước khi import" };
    }
    return { message: "Đã thêm dữ liệu", created: 1, added: 1 };
} } };
w.useService = name => services[name];
const source = fs.readFileSync(path.join(root, "static/src/js/roster_dialog.js"), "utf8")
    .replace(/^import .*;\r?$/gm, "")
    .replace("export class ImportStudentsDialog", "class ImportStudentsDialog");
w.eval(source + "\nwindow.TestImportDialog = ImportStudentsDialog;");
const templates = fs.readFileSync(path.join(root, "static/src/xml/roster_dialog.xml"), "utf8");
const pause = () => new Promise(resolve => setTimeout(resolve, 20));
async function settled(fn) {
    for (let i = 0; i < 100; i++) {
        await pause();
        if (fn()) return;
    }
    throw new Error("UI did not settle");
}
function button(label) {
    return [...w.document.querySelectorAll("button")].find(b => b.textContent.trim() === label);
}
async function upload(file) {
    const input = w.document.querySelector('input[type="file"]');
    Object.defineProperty(input, "files", { value: [file], configurable: true });
    input.dispatchEvent(new w.Event("change", { bubbles: true }));
    await pause();
}
let imported = 0;
async function mount() {
    const app = new w.owl.App(w.TestImportDialog, { templates, dev: true,
        props: { batchId: 71, batchName: "ĐATN HK1 2026 - 2027", initialPassword: "", courses,
            close() {}, onImported() { imported++; } } });
    const component = await app.mount(w.document.body);
    return { app, component };
}

(async () => {
    let { app, component } = await mount();
    assert(button("Kiểm tra dữ liệu").disabled);
    await upload(new w.File(["Excel bytes"], "students.xlsx"));
    await settled(() => !component.state.busy && !!component.state.file);
    assert.equal(calls.length, 0, "Choosing a file must not create a server record");
    button("Kiểm tra dữ liệu").click();
    await settled(() => !!component.state.preview && !component.state.busy);
    await settled(() => !!button("Xác nhận import"));
    assert.equal(calls[0].method, "preview_students");
    assert.equal(calls[0].args[0][0], 71);
    assert(!w.document.querySelector("img"), "Preview must escape spreadsheet content");
    assert(w.document.body.textContent.includes("<img src=x onerror=alert(1)>"));
    assert(w.document.body.textContent.includes("2004-12-11"));
    assert(w.document.body.textContent.includes("22T3"));
    assert(button("Xác nhận import").disabled);
    const password = w.document.getElementById("datn-roster-password");
    password.value = "   ";
    password.dispatchEvent(new w.Event("input", { bubbles: true }));
    await new Promise(resolve => w.requestAnimationFrame(resolve));
    assert(button("Xác nhận import").disabled);
    password.value = "123";
    password.dispatchEvent(new w.Event("input", { bubbles: true }));
    await settled(() => !button("Xác nhận import").disabled);
    button("Xác nhận import").click();
    button("Xác nhận import").click();
    await settled(() => !!component.state.result && !component.state.busy);
    assert.equal(calls.filter(c => c.method === "import_students").length, 1);
    assert.equal(calls.at(-1).args[4], "server-digest");
    assert.equal(calls.at(-1).args[5], "123");
    assert.equal(imported, 1);
    await settled(() => !button("Xác nhận import"));
    app.destroy();

    ({ app, component } = await mount());
    assert.equal(component.state.file, "");
    assert.equal(component.state.preview, null, "Reopening must have no saved import session");
    await upload(new w.File(["csv"], "students.csv"));
    assert.equal(component.state.file, "");
    await settled(() => w.document.body.textContent.includes("Chọn file .xlsx"));
    await upload(new w.File([new Uint8Array(5 * 1024 * 1024 + 1)], "large.xlsx"));
    assert.equal(component.state.file, "");
    await upload(new w.File(["Excel bytes"], "students.xlsx"));
    await settled(() => !component.state.busy && !!component.state.file);
    invalidRows = true;
    button("Kiểm tra dữ liệu").click();
    await settled(() => !!component.state.preview && !component.state.busy);
    await settled(() => !!button("Kiểm tra lại"));
    assert(!button("Xác nhận import"), "Rows with errors must not offer confirmation");
    const engineers = w.document.querySelector('input[name="datn-roster-course"][value="5505323"]');
    engineers.click();
    await settled(() => !component.state.preview && !!button("Kiểm tra dữ liệu"));
    assert.equal(component.state.course, "5505323");
    button("Kiểm tra dữ liệu").click();
    await settled(() => !!component.state.preview && !component.state.busy);
    assert.equal(calls.at(-1).args.at(-1), "5505323");
    await upload(new w.File(["Other bytes"], "another.xlsx"));
    await settled(() => !component.state.busy && !!component.state.file);
    assert.equal(component.state.course, "");
    assert.equal(component.state.preview, null);
    previewError = true;
    button("Kiểm tra dữ liệu").click();
    await settled(() => !component.state.busy);
    assert.equal(component.state.preview, null);
    await settled(() => w.document.body.textContent.includes("Không có quyền import"));
    assert.equal(w.localStorage.length, 0);
    app.destroy();

    let dialog;
    let dialogOptions;
    let reloads = 0;
    const env = { services: { ...services,
        dialog: { add(type, props, options) { dialog = { type, props }; dialogOptions = options; } },
        action: { async doAction(action) { assert.equal(action.tag, "reload"); reloads++; } },
        notification: { add() {} },
    } };
    actions.get("quanly_datn.pick_records")(env, { params: {
        parent_model: "quanly.hoidong", parent_id: 8, res_model: "quanly.detai",
        method: "add_topics", domain: [["trang_thai", "=", "cho_bao_ve"]], title: "Chọn đề tài",
    } });
    assert.equal(dialog.type, w.SelectCreateDialog);
    assert(dialog.props.noCreate && dialog.props.multiSelect);
    await dialog.props.onSelected([11, 12]);
    assert.equal(calls.at(-1).method, "add_topics");
    assert.equal(JSON.stringify(calls.at(-1).args), "[[8],[11,12]]");
    actions.get("quanly_datn.import_students")(env, { params: {
        batchId: 71, batchName: "ĐATN", initialPassword: "", courses,
    } });
    dialogOptions.onClose();
    assert.equal(reloads, 1);
    dialog.props.onImported();
    dialogOptions.onClose();
    assert.equal(reloads, 2);
    actions.get("quanly_datn.pick_records")(env, { params: {
        parent_model: "quanly.dotdoan", parent_id: 71, res_model: "quanly.sinhvien",
        method: "add_students", domain: [], title: "ĐATN", courses,
    } });
    const chooser = new w.owl.App(dialog.type, { templates, dev: true,
        props: { ...dialog.props, close() {} } });
    await chooser.mount(w.document.body);
    button("Kỹ sư · 12 tín chỉ · 5505323").click();
    assert.equal(dialog.type, w.SelectCreateDialog);
    assert(dialog.props.title.includes("5505323"));
    await dialog.props.onSelected([82, 83]);
    assert.equal(calls.at(-1).method, "add_students");
    assert.equal(JSON.stringify(calls.at(-1).args), '[[71],[82,83],"5505323"]');
    chooser.destroy();
    console.log("PASS: actual Owl template/render, file validation, escaped preview, double-submit guard, errors and empty reopened state");
    console.log("PASS: native picker disables create and sends IDs directly to ERD operations; no persisted wizard state");
    dom.window.close();
})().catch(error => { console.error(error); dom.window.close(); process.exitCode = 1; });
