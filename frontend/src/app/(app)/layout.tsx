import { AppHeader } from "@/components/app/app-header";

export default function AppLayout({ children }: LayoutProps<"/">) {
  return (
    <>
      <AppHeader />
      <main className="mx-auto max-w-6xl px-6 py-8">{children}</main>
    </>
  );
}
