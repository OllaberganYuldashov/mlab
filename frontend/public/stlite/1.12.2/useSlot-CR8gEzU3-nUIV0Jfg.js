import { Ft as e, N as t, ds as n, ms as r } from "./index---hHtbZg-VVKKsKiR.js";
//#region ../react/build/useSlot-CR8gEzU3.js
var i = /* @__PURE__ */ r(n(), 1);
function a(t = !0) {
	let [n, r] = (0, i.useState)(t), a = (0, i.useRef)(!1), o = (0, i.useCallback)((e) => {
		a.current = !0, r(!!e);
	}, []);
	return e(() => {
		a.current || r(!1);
	}, []), [o, n];
}
function o(e = !0) {
	let n = t(), [r, i] = a(e);
	return {
		id: i ? n : void 0,
		ref: r
	};
}
//#endregion
export { o as t };

//# sourceMappingURL=useSlot-CR8gEzU3-nUIV0Jfg.js.map