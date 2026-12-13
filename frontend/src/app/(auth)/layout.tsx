import Link from "next/link";

export default function AuthLayout({ children }: LayoutProps<"/">) {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-4 py-12">
      <Link href="/login" className="mb-8 text-xl font-semibold tracking-tight text-primary">
        SpeakSpace
      </Link>
      <div className="w-full max-w-sm">{children}</div>
    </main>
  );
}
