import { ds as e, hn as t, ms as n } from "./index---hHtbZg-VVKKsKiR.js";
//#region ../react/build/useFormReset-BOEN-Cr9.js
var r = /* @__PURE__ */ n(e(), 1);
function i(e, n, i) {
	let a = t((e) => {
		i && !e.defaultPrevented && i(n);
	});
	(0, r.useEffect)(() => {
		let t = e?.current?.form;
		return t?.addEventListener("reset", a), () => {
			t?.removeEventListener("reset", a);
		};
	}, [e]);
}
//#endregion
export { i as t };

//# sourceMappingURL=useFormReset-BOEN-Cr9-CYu9BSMa.js.map