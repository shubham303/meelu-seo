import { LocalShell } from "./local-shell";

export default function LocalLayout({ children }: { children: React.ReactNode }) {
  return <LocalShell>{children}</LocalShell>;
}
