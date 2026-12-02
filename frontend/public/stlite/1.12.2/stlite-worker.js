function le(t) {
  return t && t.__esModule && Object.prototype.hasOwnProperty.call(t, "default") ? t.default : t;
}
var O, $;
function de() {
  if ($) return O;
  $ = 1;
  function t(r) {
    if (typeof r != "string")
      throw new TypeError("Path must be a string. Received " + JSON.stringify(r));
  }
  function n(r, e) {
    for (var o = "", c = 0, i = -1, f = 0, a, g = 0; g <= r.length; ++g) {
      if (g < r.length)
        a = r.charCodeAt(g);
      else {
        if (a === 47)
          break;
        a = 47;
      }
      if (a === 47) {
        if (!(i === g - 1 || f === 1)) if (i !== g - 1 && f === 2) {
          if (o.length < 2 || c !== 2 || o.charCodeAt(o.length - 1) !== 46 || o.charCodeAt(o.length - 2) !== 46) {
            if (o.length > 2) {
              var y = o.lastIndexOf("/");
              if (y !== o.length - 1) {
                y === -1 ? (o = "", c = 0) : (o = o.slice(0, y), c = o.length - 1 - o.lastIndexOf("/")), i = g, f = 0;
                continue;
              }
            } else if (o.length === 2 || o.length === 1) {
              o = "", c = 0, i = g, f = 0;
              continue;
            }
          }
          e && (o.length > 0 ? o += "/.." : o = "..", c = 2);
        } else
          o.length > 0 ? o += "/" + r.slice(i + 1, g) : o = r.slice(i + 1, g), c = g - i - 1;
        i = g, f = 0;
      } else a === 46 && f !== -1 ? ++f : f = -1;
    }
    return o;
  }
  function s(r, e) {
    var o = e.dir || e.root, c = e.base || (e.name || "") + (e.ext || "");
    return o ? o === e.root ? o + c : o + r + c : c;
  }
  var l = {
    // path.resolve([from ...], to)
    resolve: function() {
      for (var e = "", o = !1, c, i = arguments.length - 1; i >= -1 && !o; i--) {
        var f;
        i >= 0 ? f = arguments[i] : (c === void 0 && (c = process.cwd()), f = c), t(f), f.length !== 0 && (e = f + "/" + e, o = f.charCodeAt(0) === 47);
      }
      return e = n(e, !o), o ? e.length > 0 ? "/" + e : "/" : e.length > 0 ? e : ".";
    },
    normalize: function(e) {
      if (t(e), e.length === 0) return ".";
      var o = e.charCodeAt(0) === 47, c = e.charCodeAt(e.length - 1) === 47;
      return e = n(e, !o), e.length === 0 && !o && (e = "."), e.length > 0 && c && (e += "/"), o ? "/" + e : e;
    },
    isAbsolute: function(e) {
      return t(e), e.length > 0 && e.charCodeAt(0) === 47;
    },
    join: function() {
      if (arguments.length === 0)
        return ".";
      for (var e, o = 0; o < arguments.length; ++o) {
        var c = arguments[o];
        t(c), c.length > 0 && (e === void 0 ? e = c : e += "/" + c);
      }
      return e === void 0 ? "." : l.normalize(e);
    },
    relative: function(e, o) {
      if (t(e), t(o), e === o || (e = l.resolve(e), o = l.resolve(o), e === o)) return "";
      for (var c = 1; c < e.length && e.charCodeAt(c) === 47; ++c)
        ;
      for (var i = e.length, f = i - c, a = 1; a < o.length && o.charCodeAt(a) === 47; ++a)
        ;
      for (var g = o.length, y = g - a, b = f < y ? f : y, d = -1, p = 0; p <= b; ++p) {
        if (p === b) {
          if (y > b) {
            if (o.charCodeAt(a + p) === 47)
              return o.slice(a + p + 1);
            if (p === 0)
              return o.slice(a + p);
          } else f > b && (e.charCodeAt(c + p) === 47 ? d = p : p === 0 && (d = 0));
          break;
        }
        var v = e.charCodeAt(c + p), R = o.charCodeAt(a + p);
        if (v !== R)
          break;
        v === 47 && (d = p);
      }
      var C = "";
      for (p = c + d + 1; p <= i; ++p)
        (p === i || e.charCodeAt(p) === 47) && (C.length === 0 ? C += ".." : C += "/..");
      return C.length > 0 ? C + o.slice(a + d) : (a += d, o.charCodeAt(a) === 47 && ++a, o.slice(a));
    },
    _makeLong: function(e) {
      return e;
    },
    dirname: function(e) {
      if (t(e), e.length === 0) return ".";
      for (var o = e.charCodeAt(0), c = o === 47, i = -1, f = !0, a = e.length - 1; a >= 1; --a)
        if (o = e.charCodeAt(a), o === 47) {
          if (!f) {
            i = a;
            break;
          }
        } else
          f = !1;
      return i === -1 ? c ? "/" : "." : c && i === 1 ? "//" : e.slice(0, i);
    },
    basename: function(e, o) {
      if (o !== void 0 && typeof o != "string") throw new TypeError('"ext" argument must be a string');
      t(e);
      var c = 0, i = -1, f = !0, a;
      if (o !== void 0 && o.length > 0 && o.length <= e.length) {
        if (o.length === e.length && o === e) return "";
        var g = o.length - 1, y = -1;
        for (a = e.length - 1; a >= 0; --a) {
          var b = e.charCodeAt(a);
          if (b === 47) {
            if (!f) {
              c = a + 1;
              break;
            }
          } else
            y === -1 && (f = !1, y = a + 1), g >= 0 && (b === o.charCodeAt(g) ? --g === -1 && (i = a) : (g = -1, i = y));
        }
        return c === i ? i = y : i === -1 && (i = e.length), e.slice(c, i);
      } else {
        for (a = e.length - 1; a >= 0; --a)
          if (e.charCodeAt(a) === 47) {
            if (!f) {
              c = a + 1;
              break;
            }
          } else i === -1 && (f = !1, i = a + 1);
        return i === -1 ? "" : e.slice(c, i);
      }
    },
    extname: function(e) {
      t(e);
      for (var o = -1, c = 0, i = -1, f = !0, a = 0, g = e.length - 1; g >= 0; --g) {
        var y = e.charCodeAt(g);
        if (y === 47) {
          if (!f) {
            c = g + 1;
            break;
          }
          continue;
        }
        i === -1 && (f = !1, i = g + 1), y === 46 ? o === -1 ? o = g : a !== 1 && (a = 1) : o !== -1 && (a = -1);
      }
      return o === -1 || i === -1 || // We saw a non-dot character immediately before the dot
      a === 0 || // The (right-most) trimmed path component is exactly '..'
      a === 1 && o === i - 1 && o === c + 1 ? "" : e.slice(o, i);
    },
    format: function(e) {
      if (e === null || typeof e != "object")
        throw new TypeError('The "pathObject" argument must be of type Object. Received type ' + typeof e);
      return s("/", e);
    },
    parse: function(e) {
      t(e);
      var o = { root: "", dir: "", base: "", ext: "", name: "" };
      if (e.length === 0) return o;
      var c = e.charCodeAt(0), i = c === 47, f;
      i ? (o.root = "/", f = 1) : f = 0;
      for (var a = -1, g = 0, y = -1, b = !0, d = e.length - 1, p = 0; d >= f; --d) {
        if (c = e.charCodeAt(d), c === 47) {
          if (!b) {
            g = d + 1;
            break;
          }
          continue;
        }
        y === -1 && (b = !1, y = d + 1), c === 46 ? a === -1 ? a = d : p !== 1 && (p = 1) : a !== -1 && (p = -1);
      }
      return a === -1 || y === -1 || // We saw a non-dot character immediately before the dot
      p === 0 || // The (right-most) trimmed path component is exactly '..'
      p === 1 && a === y - 1 && a === g + 1 ? y !== -1 && (g === 0 && i ? o.base = o.name = e.slice(1, y) : o.base = o.name = e.slice(g, y)) : (g === 0 && i ? (o.name = e.slice(1, a), o.base = e.slice(1, y)) : (o.name = e.slice(g, a), o.base = e.slice(g, y)), o.ext = e.slice(a, y)), g > 0 ? o.dir = e.slice(0, g - 1) : i && (o.dir = "/"), o;
    },
    sep: "/",
    delimiter: ":",
    win32: null,
    posix: null
  };
  return l.posix = l, O = l, O;
}
var ue = de(), I = /* @__PURE__ */ le(ue);
const K = "/home/pyodide", Q = (t) => `${K}/${t}`, F = (t, n) => t == null ? I.resolve(K, n) : I.resolve(Q(t), n);
function V(t, n) {
  const s = I.normalize(n), r = I.dirname(s).split(/(?=\/)/);
  let e = "";
  for (const o of r) {
    e += o;
    const c = t.FS.analyzePath(e);
    if (c.exists && c.object) {
      if (!t.FS.isDir(c.object.mode))
        throw new Error(`"${e}" already exists and is not a directory.`);
      continue;
    }
    try {
      t.FS.mkdir(e);
    } catch (i) {
      throw console.error(`Failed to create a directory "${e}"`), i;
    }
  }
}
function Y(t, n, s, l) {
  V(t, n), t.FS.writeFile(n, s, l);
}
function fe(t, n, s) {
  V(t, s), t.FS.rename(n, s);
}
const pe = "[", he = "(<=>!~", me = ";", ge = "@", ye = new RegExp(`[${pe + he + me + ge}]`);
function be(t) {
  return t.split(ye)[0].trim();
}
function U(t) {
  return t.forEach((s) => {
    let l;
    try {
      l = new URL(s);
    } catch {
      return;
    }
    if (l.protocol === "emfs:" || l.protocol === "file:")
      throw new Error(`"emfs:" and "file:" protocols are not allowed for the requirement (${s})`);
  }), t.filter((s) => be(s) === "streamlit" ? (console.warn(`Streamlit is specified in the requirements ("${s}"), but it will be ignored. A built-in version of Streamlit will be used.`), !1) : !0);
}
async function we(t) {
  const n = typeof process < "u" && process.versions?.node;
  let s;
  n ? s = (await import(
    /* webpackIgnore: true */
    "./__vite-browser-external-CPvbk0mb.js"
  )).sep : s = "/";
  const l = t.slice(0, t.lastIndexOf(s) + 1);
  if (t.endsWith(".mjs")) {
    if (n) {
      const r = await import(
        /* webpackIgnore: true */
        "./__vite-browser-external-CPvbk0mb.js"
      ), e = await import(
        /* webpackIgnore: true */
        "./__vite-browser-external-CPvbk0mb.js"
      );
      !t.includes("://") && r.isAbsolute(t) && (t = e.pathToFileURL(t).href);
    }
    return {
      scriptURL: t,
      pyodideIndexURL: l,
      isESModule: !0
    };
  } else
    return {
      scriptURL: t,
      pyodideIndexURL: l,
      isESModule: !1
    };
}
async function ve(t, n) {
  const { scriptURL: s, pyodideIndexURL: l, isESModule: r } = await we(t);
  let e;
  return r ? e = (await import(
    /* webpackIgnore: true */
    /* @vite-ignore */
    s
  )).loadPyodide : (importScripts(s), e = self.loadPyodide), e({ ...n, indexURL: l });
}
function _e(t, n, s) {
  const l = t.pyimport("pyodide"), r = (a) => l.code.find_imports(a).toJs(), e = s.map((a) => r(a)), i = Array.from(new Set(e.flat())).filter((a) => !t.runPython(`__import__('importlib').util.find_spec('${a}')`)).map((a) => t._api._import_name_to_package_name.get(a)).filter((a) => a);
  if (i.length === 0)
    return Promise.resolve();
  const f = t.loadPackage(i);
  return n(i, f), f.then();
}
function Z(t, n, s) {
  const l = _e(t, n, s);
  t.runPython(`
def __set_module_auto_load_promise__(promise):
    from streamlit.runtime.scriptrunner import script_runner
    script_runner.moduleAutoLoadPromise = promise

__set_module_auto_load_promise__`)(l);
}
async function ke(t, n, s) {
  const { line: l, column: r } = s, e = t.Script(n);
  if (l > e._code_lines.length)
    return [];
  const o = e.complete.callKwargs({
    line: l,
    column: r,
    fuzzy: !1
  }), c = [];
  for (const i of o.toJs())
    c.push({
      name: i.name,
      type: i.$type,
      // PyProxy.type is overridden in Pyodide. We need to access it this way. Ref: https://github.com/pyodide/pyodide/issues/4032
      docstring: i.docstring.callKwargs({ raw: !0 }),
      complete: i.complete
    }), i.destroy();
  return c;
}
const ee = { version: "3.0", spec_version: "2.3" }, te = "1.1";
class Se {
  items = [];
  waiters = [];
  enqueue(n) {
    const s = this.waiters.shift();
    s ? s(n) : this.items.push(n);
  }
  dequeue() {
    const n = this.items.shift();
    return n !== void 0 ? Promise.resolve(n) : new Promise((s) => {
      this.waiters.push(s);
    });
  }
}
function oe(t) {
  try {
    return decodeURIComponent(t);
  } catch {
    return t;
  }
}
function Pe(t) {
  const n = new URL(t.path, "http://stlite.local"), s = Object.entries(t.headers).map(([l, r]) => [
    new TextEncoder().encode(l.toLowerCase()),
    new TextEncoder().encode(r)
  ]);
  return {
    type: "http",
    asgi: ee,
    http_version: te,
    method: t.method.toUpperCase(),
    scheme: "http",
    path: oe(n.pathname),
    raw_path: new TextEncoder().encode(n.pathname),
    query_string: new TextEncoder().encode(n.search.replace(/^\?/, "")),
    root_path: "",
    headers: s,
    client: ["stlite", 0],
    server: ["stlite", 80]
  };
}
function Ae(t) {
  return typeof t == "string" ? new TextEncoder().encode(t) : new Uint8Array(t);
}
function ne(t) {
  return t && typeof t.toJs == "function" ? t.toJs({ dict_converter: Object.fromEntries }) : t;
}
async function q(t, n) {
  const s = Pe(n), l = Ae(n.body);
  let r = !1;
  const e = async () => r ? { type: "http.disconnect" } : (r = !0, {
    type: "http.request",
    body: l,
    more_body: !1
  });
  let o = 0;
  const c = new Headers(), i = [];
  await t(s, e, async (b) => {
    const d = ne(b);
    if (d.type === "http.response.start") {
      o = d.status ?? 0;
      const p = d.headers ?? [];
      for (const [v, R] of p)
        c.append(B(v), B(R));
    } else if (d.type === "http.response.body") {
      const p = d.body;
      p && p.byteLength > 0 && i.push(p);
    }
  });
  const a = i.reduce((b, d) => b + d.byteLength, 0), g = new Uint8Array(a);
  let y = 0;
  for (const b of i)
    g.set(b, y), y += b.byteLength;
  return { statusCode: o, headers: c, body: g };
}
function Ce(t) {
  const n = new URL(t.path, "ws://stlite.local"), s = Object.entries(t.headers ?? {}).map(([l, r]) => [
    new TextEncoder().encode(l.toLowerCase()),
    new TextEncoder().encode(r)
  ]);
  return {
    type: "websocket",
    asgi: ee,
    http_version: te,
    scheme: "ws",
    path: oe(n.pathname),
    raw_path: new TextEncoder().encode(n.pathname),
    query_string: new TextEncoder().encode(n.search.replace(/^\?/, "")),
    root_path: "",
    headers: s,
    client: ["stlite", 0],
    server: ["stlite", 80],
    subprotocols: t.subprotocols ?? []
  };
}
class Re {
  asgiApp;
  scope;
  onServerSend;
  receiveQueue = new Se();
  acceptedResolve;
  acceptedReject;
  acceptedPromise;
  appTask = null;
  closed = !1;
  constructor(n, s, l) {
    this.asgiApp = n, this.scope = s, this.onServerSend = l, this.acceptedPromise = new Promise((r, e) => {
      this.acceptedResolve = r, this.acceptedReject = e;
    });
  }
  start() {
    this.receiveQueue.enqueue({ type: "websocket.connect" });
    const n = () => this.receiveQueue.dequeue(), s = async (r) => {
      const e = ne(r);
      if (e.type === "websocket.accept") {
        this.acceptedResolve(e.subprotocol ?? null);
        return;
      }
      e.type === "websocket.close" && !this.closed && this.acceptedReject(new Error(`WebSocket closed before accept (code=${e.code ?? "?"})`)), this.onServerSend(e);
    }, l = this.asgiApp(this.scope, n, s);
    return this.appTask = Promise.resolve(l), this.appTask.catch((r) => {
      this.acceptedReject(r);
    }), this.acceptedPromise;
  }
  postClientMessage(n) {
    if (this.closed)
      return;
    const s = typeof n == "string" ? { type: "websocket.receive", text: n } : { type: "websocket.receive", bytes: n };
    this.receiveQueue.enqueue(s);
  }
  async close(n = 1e3) {
    if (!this.closed && (this.closed = !0, this.receiveQueue.enqueue({ type: "websocket.disconnect", code: n }), this.appTask))
      try {
        await this.appTask;
      } catch {
      }
  }
}
function B(t) {
  return new TextDecoder("utf-8").decode(t);
}
const H = "_streamlit_xsrf", z = "X-XSRFtoken", Ee = "/_stcore/upload_file";
function se(t, n) {
  const s = n.toLowerCase();
  return Object.entries(t).find(([r]) => r.toLowerCase() === s)?.[1];
}
function Le(t, n) {
  return se(t, n) !== void 0;
}
function Fe(t) {
  return t.split(/,(?=\s*[^;,]+=)/).map((n) => n.trim());
}
function Te(t) {
  const s = t.getSetCookie?.();
  if (s)
    return s;
  const l = t.get("set-cookie");
  return l ? Fe(l) : [];
}
function Ie(t) {
  const n = t.split(";", 1)[0] ?? "", s = n.indexOf("=");
  return s <= 0 ? null : [
    n.slice(0, s).trim(),
    n.slice(s + 1).trim()
  ];
}
function j(t) {
  return t.method !== "PUT" && t.method !== "DELETE" ? !1 : new URL(t.path, "http://stlite.local").pathname.startsWith(Ee);
}
class Me {
  cookies = /* @__PURE__ */ new Map();
  clear() {
    this.cookies.clear();
  }
  storeFromResponse(n) {
    for (const s of Te(n)) {
      const l = Ie(s);
      if (!l)
        continue;
      const [r, e] = l;
      if (r === H && e === "") {
        this.cookies.delete(r);
        continue;
      }
      this.cookies.set(r, e);
    }
  }
  getCookieHeader() {
    return Array.from(this.cookies).map(([n, s]) => `${n}=${s}`).join("; ");
  }
  needsXsrfWarmup(n) {
    return j(n) && !this.cookies.get(H);
  }
  applyToRequest(n) {
    const s = this.getCookieHeader(), l = this.cookies.get(H);
    if (!s && !(l && j(n)))
      return n;
    const r = { ...n.headers };
    if (s) {
      const e = se(r, "cookie");
      for (const o of Object.keys(r))
        o.toLowerCase() === "cookie" && delete r[o];
      r.Cookie = e ? `${e}; ${s}` : s;
    }
    return l && j(n) && !Le(r, z) && (r[z] = l), {
      ...n,
      headers: r
    };
  }
}
let D = null, N = Promise.resolve(), W = !1;
async function xe(t, n, s, l, r) {
  const { files: e, archives: o, requirements: c, prebuiltPackageNames: i, wheels: f, installs: a, pyodideUrl: g = t, streamlitConfig: y, idbfsMountpoints: b, nodefsMountpoints: d, moduleAutoLoad: p, env: v, languageServer: R } = s, C = U(c);
  D ? (r("Pyodide is already loaded."), console.debug("Pyodide is already loaded.")) : (r("Loading Pyodide."), console.debug("Loading Pyodide."), D = ve(g, {
    stdout: console.log,
    stderr: console.error
  }), console.debug("Loaded Pyodide"));
  const k = (
    // XXX: `{ FS: any }` is a temporary workaround to fix the type error.
    await D
  );
  if (v) {
    console.debug("Setting environment variables", v);
    const m = k.pyimport("os");
    m.environ.update(k.toPy(v)), console.debug("Set environment variables", m.environ);
  }
  let L = !1;
  b && (L = !0, b.forEach((m) => {
    k.FS.mkdir(m), k.FS.mount(k.FS.filesystems.IDBFS, {}, m);
  }), await new Promise((m, _) => {
    k.FS.syncfs(!0, (A) => {
      A ? _(A) : m();
    });
  })), d && Object.entries(d).forEach(([m, _]) => {
    k.FS.mkdir(m), k.FS.mount(k.FS.filesystems.NODEFS, { root: _ }, m);
  }), r("Mounting files.");
  const T = [];
  await Promise.all(Object.keys(e).map(async (m) => {
    const _ = e[m];
    m = F(n, m);
    let A;
    "url" in _ ? (console.debug(`Fetch a file from ${_.url}`), A = await fetch(_.url).then((E) => E.arrayBuffer()).then((E) => new Uint8Array(E))) : A = _.data, console.debug(`Write a file "${m}"`), Y(k, m, A, e.opts), m.endsWith(".py") && T.push(m);
  })), r("Unpacking archives."), await Promise.all(o.map(async (m) => {
    let _;
    "url" in m ? (console.debug(`Fetch an archive from ${m.url}`), _ = await fetch(m.url).then((ce) => ce.arrayBuffer())) : _ = m.buffer;
    const { format: A, options: E } = m;
    console.debug("Unpack an archive", { format: A, options: E }), k.unpackArchive(_, A, E);
  })), await k.loadPackage("micropip");
  const S = k.pyimport("micropip");
  r("Installing packages."), console.debug("Installing the prebuilt packages:", i), await k.loadPackage(i), console.debug("Installed the prebuilt packages");
  const M = async () => {
    console.debug("Installing the packages:", {
      requirements: C,
      systemPackagesInstalled: W
    });
    const m = [];
    W || (console.debug("System packages will be installed"), f && (m.push(f.streamlit), m.push(f.stliteLib)), R && m.push("jedi"));
    const _ = [...m, ...C];
    console.debug("Installing the packages:", _), await S.install.callKwargs(_, { keep_going: !0 }), m.length > 0 && (console.debug("Installed the system packages"), W = !0), console.debug("Installed the packages");
  }, h = N.then(() => M());
  if (N = h.catch((m) => {
    console.error("Package installation failed:", m);
  }), await h, a && (console.debug("Installing the additional requirements"), await Promise.all(a.map(({ requirements: m, options: _ }) => {
    const A = U(m);
    return console.debug("Installing the requirements:", A), S.install.callKwargs(A, _ ?? {});
  }))), p) {
    const m = T.map((_) => k.FS.readFile(_, { encoding: "utf8" }));
    Z(k, l, m);
  }
  k.pyimport("importlib").invalidate_caches();
  const u = k.pyimport("stlite_lib.runtime_init");
  u.install_pyodide_patches(), r("Loading streamlit package."), console.debug("Loading the Streamlit package"), u.preload_streamlit_runtime(), console.debug("Loaded the Streamlit package"), r("Setting up the loggers."), console.debug("Setting the loggers");
  const w = (m, _) => {
    m >= 40 ? console.error(_) : m >= 30 ? console.warn(_) : m >= 20 ? console.info(_) : console.debug(_);
  }, P = (y?.["logger.level"] ?? "INFO").toString(), ie = y?.["logger.messageFormat"] ?? "%(asctime)s %(message)s";
  if (u.disable_streamlit_logger_overrides(), u.setup_streamlit_logging_with_callback(P, ie, w), console.debug("Set the loggers"), r("Mocking some Streamlit functions for the browser environment."), console.debug("Mocking some Streamlit functions"), u.disable_runtime_message_cache(), console.debug("Mocked some Streamlit functions"), L) {
    r("Setting up the IndexedDB filesystem synchronizer."), console.debug("Setting up the IndexedDB filesystem synchronizer");
    let m = !1;
    const _ = () => {
      console.debug("The script has finished. Syncing the filesystem."), m || (m = !0, k.FS.syncfs(!1, (E) => {
        m = !1, E && console.error(E);
      }));
    };
    (await k.runPython(`
def __setup_script_finished_callback__(callback):
    from streamlit.runtime.app_session import AppSession
    from streamlit.runtime.scriptrunner import ScriptRunnerEvent

    def wrap_app_session_on_scriptrunner_event(original_method):
        def wrapped(self, *args, **kwargs):
            if "event" in kwargs:
                event = kwargs["event"]
                if event == ScriptRunnerEvent.SCRIPT_STOPPED_WITH_SUCCESS or event == ScriptRunnerEvent.SCRIPT_STOPPED_FOR_RERUN or event == ScriptRunnerEvent.SHUTDOWN:
                    callback()
            return original_method(self, *args, **kwargs)
        return wrapped

    AppSession._on_scriptrunner_event = wrap_app_session_on_scriptrunner_event(AppSession._on_scriptrunner_event)

__setup_script_finished_callback__`))(_), console.debug("Set up the IndexedDB filesystem synchronizer");
  }
  console.debug("Setting up the Streamlit configuration");
  const ae = n != null;
  u.configure_streamlit(k.toPy(y ?? {}), ae), console.debug("Set up the Streamlit configuration");
  let x;
  if (R) {
    r("Loading auto-completion engine."), console.debug("Loading Jedi");
    try {
      x = await k.pyimport("jedi"), console.debug("Loaded Jedi");
    } catch (m) {
      console.error("Failed to load Jedi:", m), x = void 0;
    }
  }
  return {
    pyodide: k,
    micropip: S,
    jedi: x,
    initData: s
  };
}
async function J(t, n, s) {
  const l = F(n, s);
  console.debug("Preparing the Streamlit environment");
  const { prepare: r } = t.pyimport("stlite_lib.bootstrap");
  r(l, []), console.debug("Prepared the Streamlit environment"), console.debug("Booting up the Streamlit ASGI app");
  const e = t.pyimport("stlite_lib.asgi_app"), [o, c, i] = await e.start_resident_app(l, n ? Q(n) : void 0);
  return e.bind_runtime_to_current_context(o), console.debug("Booted up the Streamlit ASGI app"), { boundAsgiApp: c, lifespanState: i };
}
async function Oe(t, n) {
  const { run_lifespan_shutdown: s } = t.pyimport("stlite_lib.asgi_app");
  await s(n.lifespanState), n.lifespanState.destroy();
}
function X(t, n, s, l) {
  function r(b) {
    n({
      type: "event:loadProgress",
      data: {
        message: b
      }
    });
  }
  const e = (b, d) => {
    const p = new MessageChannel();
    n({
      type: "event:moduleAutoLoad",
      data: {
        packagesToLoad: b
      }
    }, [p.port2]), d.then((v) => {
      p.port1.postMessage({
        type: "moduleAutoLoad:success",
        data: {
          loadedPackages: v
        }
      }), p.port1.close();
    }).catch((v) => {
      throw p.port1.postMessage({
        type: "moduleAutoLoad:error",
        error: v
      }), p.port1.close(), v;
    });
  };
  let o = null, c = null, i = null;
  const f = new Me();
  async function a(b, d) {
    console.debug("stlite XSRF warmup before upload", { requestPath: d });
    const p = await q(b, f.applyToRequest({
      method: "GET",
      path: "/_stcore/health",
      headers: { host: "stlite.local" },
      body: ""
    }));
    f.storeFromResponse(p.headers), console.debug("stlite XSRF warmup response", {
      requestPath: d,
      statusCode: p.statusCode
    });
  }
  async function g(b, d) {
    f.needsXsrfWarmup(d) && await a(b, d.path);
    const p = f.applyToRequest(d), v = await q(b, p);
    return f.storeFromResponse(v.headers), v;
  }
  const y = async (b) => {
    const d = b.data;
    if (d.type === "initData") {
      const h = d.data, u = {
        ...s,
        ...h
      };
      console.debug("Initial data", u), o = xe(t, l, u, e, r), o.then(({ pyodide: w }) => (r("Booting up the Streamlit server."), c = J(w, l, u.entrypoint), c)).then(() => {
        n({
          type: "event:loadFinished"
        });
      }).catch((w) => {
        console.error(w), n({
          type: "event:loadError",
          data: {
            error: w
          }
        });
      });
      return;
    }
    if (!o)
      throw new Error("Pyodide initialization has not been started yet.");
    if (!c)
      throw new Error("Streamlit ASGI app has not been started yet.");
    const p = await o, v = p.pyodide, R = p.micropip, C = p.jedi, { moduleAutoLoad: k } = p.initData;
    let L = await c;
    const T = b.ports[0];
    function S(h) {
      T.postMessage(h);
    }
    function M(h) {
      if (h.type !== "websocket.send")
        return;
      const u = h.bytes;
      if (u) {
        const P = u.buffer.slice(u.byteOffset, u.byteOffset + u.byteLength);
        n({ type: "websocket:message", data: { payload: P } }, [P]);
        return;
      }
      const w = h.text;
      typeof w == "string" && n({ type: "websocket:message", data: { payload: w } });
    }
    try {
      switch (d.type) {
        case "reboot": {
          console.debug("Reboot the Streamlit server", d.data);
          const { entrypoint: h } = d.data;
          i && (await i.close(), i = null), await Oe(v, L), f.clear(), console.debug("Booting up the Streamlit ASGI app"), c = J(v, l, h), L = await c, console.debug("Booted up the Streamlit ASGI app"), S({
            type: "reply"
          });
          break;
        }
        case "websocket:connect": {
          console.debug("websocket:connect", d.data);
          const { path: h } = d.data, u = f.getCookieHeader();
          i && (await i.close(), i = null);
          const w = Ce({
            path: h,
            headers: {
              host: "stlite.local",
              origin: "http://stlite.local",
              ...u ? { cookie: u } : {}
            }
          });
          i = new Re(L.boundAsgiApp, w, M), await i.start(), S({
            type: "reply"
          });
          break;
        }
        case "websocket:send": {
          console.debug("websocket:send", d.data);
          const { payload: h } = d.data;
          i && i.postClientMessage(h);
          break;
        }
        case "http:request": {
          console.debug("http:request", d.data);
          const { request: h } = d.data;
          g(L.boundAsgiApp, h).then((u) => {
            S({
              type: "http:response",
              data: {
                response: {
                  statusCode: u.statusCode,
                  headers: new Map(u.headers.entries()),
                  body: u.body
                }
              }
            });
          }).catch((u) => {
            console.error("http:request dispatch failed", u), S({
              type: "http:response",
              data: {
                response: {
                  statusCode: 500,
                  headers: /* @__PURE__ */ new Map([
                    ["content-type", "text/plain; charset=utf-8"]
                  ]),
                  body: new TextEncoder().encode(`Internal server error: ${String(u)}`)
                }
              }
            });
          });
          break;
        }
        case "file:write": {
          const { path: h, data: u, opts: w } = d.data, P = F(l, h);
          k && typeof u == "string" && P.endsWith(".py") && (console.debug(`Auto install the requirements in ${P}`), Z(v, e, [u])), console.debug(`Write a file "${P}"`), Y(v, P, u, w), S({
            type: "reply"
          });
          break;
        }
        case "file:rename": {
          const { oldPath: h, newPath: u } = d.data, w = F(l, h), P = F(l, u);
          console.debug(`Rename "${w}" to ${P}`), fe(v, w, P), S({
            type: "reply"
          });
          break;
        }
        case "file:unlink": {
          const { path: h } = d.data, u = F(l, h);
          console.debug(`Remove "${u}`), v.FS.unlink(u), S({
            type: "reply"
          });
          break;
        }
        case "file:read": {
          const { path: h, opts: u } = d.data;
          console.debug(`Read "${h}"`);
          const w = v.FS.readFile(h, u);
          S({
            type: "reply:file:read",
            data: {
              content: w
            }
          });
          break;
        }
        case "install": {
          const { requirements: h, options: u } = d.data, w = U(h);
          console.debug("Install the requirements:", w), await R.install.callKwargs(w, u ?? {}).then(() => {
            console.debug("Successfully installed"), S({
              type: "reply"
            });
          });
          break;
        }
        case "setEnv": {
          const { env: h } = d.data;
          v.pyimport("os").environ.update(v.toPy(h)), console.debug("Successfully set the environment variables", h), S({
            type: "reply"
          });
          break;
        }
        case "code_completion": {
          if (!C)
            throw new Error("Jedi is not installed");
          const { code: h, line: u, column: w } = d.data, P = await ke(C, h, {
            line: u,
            column: w
          });
          S({
            type: "reply:code_completion",
            data: {
              codeCompletions: P
            }
          });
          break;
        }
        case "run_python": {
          const { code: h } = d.data;
          console.debug("Run python code", h);
          const u = await v.runPythonAsync(h);
          let w;
          u instanceof v.ffi.PyProxy ? (console.debug("The result is a PyProxy object"), w = u.toJs(), u.destroy(), console.debug("Converted the result to a JS object", w)) : (w = u, console.debug("The result is a JS primitive", w)), S({
            type: "reply:run_python",
            data: {
              result: w
            }
          });
          break;
        }
        case "add_mock_package": {
          const { name: h, version: u, modules: w, persistent: P } = d.data;
          console.debug("Add a mock package:", {
            name: h,
            version: u,
            modules: w,
            persistent: P
          }), R.add_mock_package.callKwargs({
            name: h,
            version: u,
            modules: v.toPy(w),
            persistent: P
          }), S({
            type: "reply"
          });
          break;
        }
      }
    } catch (h) {
      if (console.error(h), !(h instanceof Error))
        throw h;
      const u = new Error(h.message);
      u.name = h.name, u.stack = h.stack, S({
        type: "reply",
        error: u
      });
    }
  };
  return n({
    type: "event:envSetup"
  }), y;
}
const re = "abcdefghijklmnopqrstuvwxyz", He = re.length;
function je(t) {
  let n = "";
  for (let s = 0; s < t; s++) {
    const l = Math.floor(Math.random() * He);
    n += re[l];
  }
  return n;
}
const G = "https://cdn.jsdelivr.net/pyodide/v314.0.3/full/pyodide.mjs";
if ("postMessage" in self)
  self.onmessage = X(G, (t, n) => n ? self.postMessage(t, n) : self.postMessage(t));
else {
  const t = [];
  self.onconnect = (n) => {
    let s;
    do
      s = je(4);
    while (t.includes(s));
    t.push(s), console.debug("SharedWorker mode.", { appId: s });
    const l = n.ports[0];
    l.onmessage = X(G, (r, e) => e ? l.postMessage(r, e) : l.postMessage(r), void 0, s), l.start();
  };
}
//# sourceMappingURL=worker-BFpTvJBe.js.map
