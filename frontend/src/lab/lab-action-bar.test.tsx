import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import messages from "../i18n/uz.json";
import LabActionBar from "./LabActionBar";
import type { KernelStatus } from "./useKernelStatus";

afterEach(cleanup);

describe("LabActionBar (D-01, D-19, #580)", () => {
  it("4 ta asosiy amal, saqlanish holati va qayta ishga tushirish tugmasini ko'rsatadi", async () => {
    const onRunAll = vi.fn();
    const onStop = vi.fn();
    const onRestart = vi.fn();
    const onCheck = vi.fn();
    const onSubmit = vi.fn();
    const user = userEvent.setup();

    render(
      <LabActionBar
        onRunAll={onRunAll}
        running={false}
        onStop={onStop}
        onRestart={onRestart}
        onCheck={onCheck}
        checking={false}
        onSubmit={onSubmit}
        submitting={false}
        helpSlot={
          <button type="button" className="btn-help btn-sm">
            {messages["lab.help.ask"]}
          </button>
        }
        saveIndicator={<span>Saqlandi: 14:25</span>}
        kernelStatus="ready"
      />,
    );

    const toolbar = screen.getByRole("toolbar", {
      name: messages["lab.actions.toolbar"],
    });
    expect(toolbar).toBeInTheDocument();

    const runAllBtn = screen.getByRole("button", { name: messages["lab.runAll"] });
    const checkBtn = screen.getByRole("button", { name: messages["lab.check.button"] });
    const submitBtn = screen.getByRole("button", { name: messages["lab.submit.button"] });
    const helpBtn = screen.getByRole("button", { name: messages["lab.help.ask"] });
    const restartBtn = screen.getByRole("button", { name: messages["lab.restart"] });

    expect(checkBtn).toHaveClass("btn-secondary");
    expect(submitBtn).toHaveClass("btn-primary");
    expect(helpBtn).toHaveClass("btn-help");
    expect(screen.getByText("Saqlandi: 14:25")).toBeInTheDocument();
    expect(screen.getByText(messages["lab.kernel.ready"])).toBeInTheDocument();

    await user.click(runAllBtn);
    await user.click(checkBtn);
    await user.click(submitBtn);
    await user.click(restartBtn);
    expect(onRunAll).toHaveBeenCalledOnce();
    expect(onCheck).toHaveBeenCalledOnce();
    expect(onSubmit).toHaveBeenCalledOnce();
    expect(onRestart).toHaveBeenCalledOnce();
  });

  it.each<[KernelStatus, string]>([
    ["loading", messages["lab.kernel.loading"]],
    ["ready", messages["lab.kernel.ready"]],
    ["busy", messages["lab.kernel.busy"]],
  ])("Python kernel holati '%s' -> '%s'", (kernelStatus, expectedText) => {
    render(
      <LabActionBar
        onRunAll={vi.fn()}
        running={kernelStatus === "busy"}
        onStop={vi.fn()}
        onRestart={vi.fn()}
        kernelStatus={kernelStatus}
      />,
    );
    const indicator = screen.getByTestId("kernel-status");
    expect(indicator).toHaveAttribute("data-kernel-state", kernelStatus);
    expect(indicator).toHaveTextContent(expectedText);
  });

  it("bajarilayotganda To'xtatish tugmasi chiqadi va banner ko'rsatiladi", async () => {
    const onStop = vi.fn();
    const user = userEvent.setup();
    render(
      <LabActionBar
        onRunAll={vi.fn()}
        running={true}
        onStop={onStop}
        onRestart={vi.fn()}
        kernelStatus="busy"
        banner={<div role="status">Navbatdasiz</div>}
      />,
    );
    expect(screen.getByRole("button", { name: messages["lab.runAll"] })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: messages["lab.stop"] }));
    expect(onStop).toHaveBeenCalledOnce();
    expect(screen.getByText("Navbatdasiz")).toBeInTheDocument();
  });
});
