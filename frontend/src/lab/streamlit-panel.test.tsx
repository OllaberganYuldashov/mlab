import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import pkg from "../../package.json";
import lock from "../../pyodide.lock.json";
import messages from "../i18n/uz.json";
import type { Notebook } from "./notebook";
import StreamlitPanel from "./StreamlitPanel";
import {
  findAppSource,
  type MountFn,
  mountOptions,
  STLITE_VERSION,
} from "./stlite";

const fake = vi.hoisted(() => ({ restarted: 0, warmed: 0 }));
vi.mock("./runtime", () => ({
  getRuntime: () => ({
    restart: () => {
      fake.restarted += 1;
    },
    warmup: () => {
      fake.warmed += 1;
    },
  }),
}));

const APP = "# app.py\nimport streamlit as st\nst.write('salom')";
const nb = (...sources: string[]): Notebook => ({
  format: 1,
  cells: sources.map((source, i) => ({
    id: `c${i}`,
    type: "code" as const,
    source,
  })),
});

afterEach(() => {
  cleanup();
  fake.restarted = 0;
  fake.warmed = 0;
});

describe("LAB-08: stlite sozlamalari", () => {
  it("ilova katagi — birinchi qatori # app.py bo'lgan kod katagi", () => {
    expect(findAppSource(nb("x = 1", APP))).toBe(APP);
    expect(findAppSource(nb("x = 1", "  #app.py  \nst.write(1)"))).toContain(
      "st.write",
    );
    expect(findAppSource(nb("x = 1  # app.py"))).toBeNull();
    const markdown: Notebook = {
      format: 1,
      cells: [{ id: "m", type: "markdown", source: "# app.py" }],
    };
    expect(findAppSource(markdown)).toBeNull();
  });

  it("hamma URL o'z origin'da (CDN yo'q), mlab moduli ilovaga qo'shiladi", () => {
    const options = mountOptions(APP, "https://mlab.example");
    const urls = JSON.stringify([
      options.requirements,
      options.pyodideUrl,
      options.wheelUrls,
    ]);
    for (const url of urls.match(/https?:\/\/[^"]+/g) ?? [])
      expect(url.startsWith("https://mlab.example/")).toBe(true);
    expect(options.files).toMatchObject({
      "app.py": APP,
      "mlab.py": expect.stringContaining("def load(name)"),
    });
    expect(options.pyodideUrl).toBe(
      `https://mlab.example/pyodide/${lock.version}/pyodide.mjs`,
    );
  });

  it("versiya package.json bilan bir xil (aniq versiya, ADR-0008)", () => {
    expect(STLITE_VERSION).toBe(pkg.dependencies["@stlite/browser"]);
    expect(STLITE_VERSION).toMatch(/^\d+\.\d+\.\d+$/);
  });
});

describe("LAB-08: veb ilova paneli", () => {
  it("ilova katagi bo'lmasa — tushunarli xabar, Python to'xtatilmaydi", async () => {
    const loader = vi.fn();
    render(<StreamlitPanel getNotebook={() => nb("x = 1")} loader={loader} />);
    await userEvent.click(
      screen.getByRole("button", { name: messages["lab.app.run"] }),
    );
    expect(screen.getByRole("alert")).toHaveTextContent(
      messages["lab.app.noCell"],
    );
    expect(loader).not.toHaveBeenCalled();
    expect(fake.restarted).toBe(0);
  });

  it("ishga tushiradi (notebook Python'i to'xtaydi), qayta ishga tushiradi va to'xtatadi", async () => {
    const unmount = vi.fn();
    const mount = vi.fn<MountFn>(() => ({ unmount }));
    render(
      <StreamlitPanel
        getNotebook={() => nb("x = 1", APP)}
        loader={() => Promise.resolve(mount)}
      />,
    );
    const user = userEvent.setup();
    await user.click(
      screen.getByRole("button", { name: messages["lab.app.run"] }),
    );
    const restart = await screen.findByRole("button", {
      name: messages["lab.app.restart"],
    });
    expect(fake.restarted).toBe(1);
    expect(mount).toHaveBeenCalledTimes(1);
    expect(mount.mock.calls[0]?.[0]).toMatchObject({
      entrypoint: "app.py",
      files: { "app.py": APP },
    });
    expect(mount.mock.calls[0]?.[1]).toBe(screen.getByTestId("stlite-app"));

    await user.click(restart);
    await vi.waitFor(() => expect(mount).toHaveBeenCalledTimes(2));
    expect(unmount).toHaveBeenCalledTimes(1);

    await user.click(
      screen.getByRole("button", { name: messages["lab.app.stop"] }),
    );
    expect(unmount).toHaveBeenCalledTimes(2);
    expect(fake.warmed).toBe(1);
    expect(
      screen.getByRole("button", { name: messages["lab.app.run"] }),
    ).toBeInTheDocument();
  });

  it("sahifadan chiqilganda ilova o'chiriladi", async () => {
    const unmount = vi.fn();
    const { unmount: leave } = render(
      <StreamlitPanel
        getNotebook={() => nb(APP)}
        loader={() => Promise.resolve(() => ({ unmount }))}
      />,
    );
    await userEvent.click(
      screen.getByRole("button", { name: messages["lab.app.run"] }),
    );
    await screen.findByRole("button", { name: messages["lab.app.stop"] });
    leave();
    expect(unmount).toHaveBeenCalledTimes(1);
  });

  it("stlite yuklanmasa — xato xabari, tugma yana faol", async () => {
    render(
      <StreamlitPanel
        getNotebook={() => nb(APP)}
        loader={() => Promise.reject(new Error("404"))}
      />,
    );
    await userEvent.click(
      screen.getByRole("button", { name: messages["lab.app.run"] }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      messages["lab.app.failed"],
    );
    expect(
      screen.getByRole("button", { name: messages["lab.app.run"] }),
    ).toBeEnabled();
  });
});
