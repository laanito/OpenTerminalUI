import { act, fireEvent, render, screen, within, waitFor } from "@testing-library/react";
import { beforeEach, expect, it, vi } from "vitest";
import { PluginsPage } from "../pages/Plugins/Plugins";
import { fetchPlugins, reloadPlugin, setPluginEnabled } from "../api/client";
vi.mock("../api/client", () => ({ fetchPlugins: vi.fn(), reloadPlugin: vi.fn(), setPluginEnabled: vi.fn() }));
const name = "A complete host-installed Python plugin name across multiple words";
const plugin = { id: "local@long-plugin", name, version: "0", author: "A full author identity", entry_point: "host_tools.very_long_module:Plugin", description: "A full description of this installation-wide plugin", required_permissions: ["declared.permission.with.a.long.name"], enabled: false };
const enable = () => screen.getByRole("button", { name: `Enable plugin ${name}` });
beforeEach(() => { vi.mocked(fetchPlugins).mockReset().mockResolvedValue([plugin]); vi.mocked(reloadPlugin).mockReset().mockResolvedValue(); vi.mocked(setPluginEnabled).mockReset().mockResolvedValue(); });
it("retains full manifests and declarations without claiming permissions are granted", async () => {
  render(<PluginsPage />); await screen.findByRole("heading", { name }); expect(screen.getByText(/Version: 0/)).toBeVisible(); expect(screen.getByText(plugin.description)).toBeVisible();
  fireEvent.click(screen.getByText(`Manifest details · ${plugin.id}`, { selector: "summary" })); expect(screen.getByText(plugin.entry_point)).toBeVisible(); expect(screen.getByText(plugin.author)).toBeVisible(); expect(screen.getByText(plugin.required_permissions[0])).toBeVisible();
  expect(screen.getByText(/Manifest permissions are declarations/)).toBeVisible(); expect(setPluginEnabled).not.toHaveBeenCalled();
});
it("preserves enable/disable/reload contracts and reads state again instead of mutating cards optimistically", async () => {
  render(<PluginsPage />); await screen.findByRole("heading", { name }); vi.mocked(fetchPlugins).mockResolvedValueOnce([{ ...plugin, enabled: true }]); fireEvent.click(enable());
  await waitFor(() => expect(setPluginEnabled).toHaveBeenCalledWith(plugin.id, true)); const disable = await screen.findByRole("button", { name: `Disable plugin ${name}` }); expect(screen.getByText(/request completed/)).toHaveFocus(); vi.mocked(fetchPlugins).mockResolvedValueOnce([plugin]); fireEvent.click(disable);
  await waitFor(() => expect(setPluginEnabled).toHaveBeenLastCalledWith(plugin.id, false)); await screen.findByRole("button", { name: `Enable plugin ${name}` }); fireEvent.click(screen.getByRole("button", { name: `Reload plugin ${name}` }));
  await waitFor(() => expect(reloadPlugin).toHaveBeenCalledWith(plugin.id)); await waitFor(() => expect(fetchPlugins).toHaveBeenCalledTimes(4));
});
it("prevents repeated/cross-card actions and refreshes while a mutation is pending", async () => {
  let release!: () => void; vi.mocked(setPluginEnabled).mockImplementationOnce(() => new Promise(resolve => { release = resolve; })); vi.mocked(fetchPlugins).mockResolvedValue([plugin, { ...plugin, id: "second", name: "Second plugin" }]); render(<PluginsPage />); const button = await screen.findByRole("button", { name: `Enable plugin ${name}` });
  fireEvent.click(button); fireEvent.click(button); fireEvent.click(screen.getByRole("button", { name: "Reload plugin Second plugin" })); expect(setPluginEnabled).toHaveBeenCalledTimes(1); expect(reloadPlugin).not.toHaveBeenCalled(); expect(screen.getByRole("button", { name: "Refresh plugin list" })).toBeDisabled();
  await act(async () => release()); await waitFor(() => expect(screen.getByRole("button", { name: "Refresh plugin list" })).toBeEnabled());
});
it("withholds uncertain state after an action failure and requires a fresh read before another action", async () => {
  vi.mocked(setPluginEnabled).mockRejectedValueOnce(new Error("PRIVATE_HOST_PATH")); render(<PluginsPage />); fireEvent.click(await screen.findByRole("button", { name: `Enable plugin ${name}` }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Current state is unverified"); expect(screen.getByRole("alert")).toHaveFocus(); expect(screen.queryByRole("article")).not.toBeInTheDocument(); expect(screen.queryByText("PRIVATE_HOST_PATH")).not.toBeInTheDocument(); expect(fetchPlugins).toHaveBeenCalledTimes(1);
  fireEvent.click(screen.getByRole("button", { name: "Refresh plugin list" })); await screen.findByRole("heading", { name }); expect(screen.getByRole("alert")).toHaveTextContent("no retry was sent"); expect(setPluginEnabled).toHaveBeenCalledTimes(1);
});
it("distinguishes a completed action from failed post-action list retrieval", async () => {
  render(<PluginsPage />); await screen.findByRole("heading", { name }); vi.mocked(fetchPlugins).mockRejectedValueOnce(new Error("PRIVATE_LIST")); fireEvent.click(enable());
  expect(await screen.findByRole("alert")).toHaveTextContent("no previous plugin states or actions"); expect(screen.getByText(/request completed/)).toBeVisible(); expect(screen.queryByRole("article")).not.toBeInTheDocument(); expect(setPluginEnabled).toHaveBeenCalledTimes(1);
});
it("separates loading, administrator denial, empty discovery and retry without writes", async () => {
  vi.mocked(fetchPlugins).mockRejectedValueOnce(new Error("PRIVATE_403")); render(<PluginsPage />); expect(screen.queryByText(/No plugins discovered/)).not.toBeInTheDocument();
  expect(await screen.findByRole("alert")).toHaveTextContent("local administrator session"); expect(screen.queryByText(/PRIVATE_/)).not.toBeInTheDocument(); vi.mocked(fetchPlugins).mockResolvedValueOnce([]); fireEvent.click(screen.getByRole("button", { name: "Refresh plugin list" })); await screen.findByText("No plugins discovered in this installation."); expect(reloadPlugin).not.toHaveBeenCalled(); expect(setPluginEnabled).not.toHaveBeenCalled();
});
it("rejects ambiguous/unknown action states and malformed permission declarations", async () => {
  vi.mocked(fetchPlugins).mockResolvedValueOnce([{ ...plugin, enabled: null }] as any); render(<PluginsPage />); await screen.findByRole("alert");
  for (const data of [[plugin, plugin], [{ ...plugin, required_permissions: [null] }]]) { vi.mocked(fetchPlugins).mockResolvedValueOnce(data as any); fireEvent.click(screen.getByRole("button", { name: "Refresh plugin list" })); await waitFor(() => expect(screen.getByRole("button", { name: "Refresh plugin list" })).toBeEnabled()); expect(screen.queryByRole("article")).not.toBeInTheDocument(); }
  expect(setPluginEnabled).not.toHaveBeenCalled();
});
