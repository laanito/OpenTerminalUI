import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
const api = vi.hoisted(() => ({ change: vi.fn(), logout: vi.fn(), navigate: vi.fn() }));
vi.mock("../contexts/AuthContext", () => ({ useAuth: () => ({ changePassword: api.change, logout: api.logout }) }));
vi.mock("react-router-dom", async () => ({ ...await vi.importActual<typeof import("react-router-dom")>("react-router-dom"), useNavigate: () => api.navigate }));
import { PasswordChangeForm } from "../components/auth/PasswordChangeForm";
const fill = (label: string, value: string) => fireEvent.change(screen.getByLabelText(label, { exact: true }), { target: { value } });
const submit = () => fireEvent.submit(screen.getByRole("button", { name: /^(Change password and sign out|Changing password…)$/ }).closest("form")!);
function mount() { const view = render(<MemoryRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}><PasswordChangeForm /></MemoryRouter>); fireEvent.click(screen.getByText("Change password", { selector: "summary" })); return view; }
beforeEach(() => { vi.clearAllMocks(); api.change.mockResolvedValue(undefined); });
it("requires current password and matching byte-bounded new credentials", () => {
  mount(); fill("New password", "new-password"); fill("Confirm new password", "other-password"); submit(); expect(screen.getByRole("alert")).toHaveTextContent("matching"); expect(api.change).not.toHaveBeenCalled();
  fill("Current password", "old-password"); fill("New password", "😀".repeat(19)); fill("Confirm new password", "😀".repeat(19)); submit(); expect(api.change).not.toHaveBeenCalled();
});
it("submits only the credential pair, clears secrets and signs out on confirmed success", async () => {
  mount(); fill("Current password", "old-password"); fill("New password", "new-password"); fill("Confirm new password", "new-password"); await act(async () => submit());
  expect(api.change).toHaveBeenCalledWith("old-password", "new-password"); expect(api.logout).toHaveBeenCalledTimes(1); expect(api.navigate).toHaveBeenCalledWith("/login", { replace: true, state: { passwordChanged: true } }); expect(screen.getByLabelText("New password", { exact: true })).toHaveValue("");
});
it("retains failed masked drafts without logging out or navigating", async () => {
  api.change.mockRejectedValueOnce(new Error("Private backend context")); mount(); fill("Current password", "wrong-password"); fill("New password", "new-password"); fill("Confirm new password", "new-password"); await act(async () => submit());
  expect(screen.getByRole("alert")).toHaveTextContent("retry manually"); expect(screen.queryByText(/Private backend/)).not.toBeInTheDocument(); expect(screen.getByLabelText("Current password")).toHaveAttribute("type", "password"); expect(screen.getByLabelText("Current password")).toHaveValue("wrong-password"); expect(api.logout).not.toHaveBeenCalled(); expect(api.navigate).not.toHaveBeenCalled();
});
it("guards duplicate submits and signs out after an abandoned successful request without redirecting", async () => {
  let done!: () => void; api.change.mockImplementationOnce(() => new Promise<void>(resolve => { done = resolve; })); const view = mount(); fill("Current password", "old-password"); fill("New password", "new-password"); fill("Confirm new password", "new-password"); submit(); submit(); expect(api.change).toHaveBeenCalledTimes(1); expect(within(screen.getByRole("region", { name: "Change password" })).getByRole("button")).toBeDisabled(); view.unmount(); await act(async () => done()); expect(api.logout).toHaveBeenCalledTimes(1); expect(api.navigate).not.toHaveBeenCalled();
});
