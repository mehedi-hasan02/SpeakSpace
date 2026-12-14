import { ChartLineIcon, NotebookPenIcon, UsersIcon } from "lucide-react";

import { Brand } from "@/components/app/brand";

const FEATURES = [
  { icon: UsersIcon, text: "Talk in small groups with AI members who sound like real colleagues." },
  { icon: NotebookPenIcon, text: "A silent teacher listens and writes your speaking report." },
  { icon: ChartLineIcon, text: "See your grammar, vocabulary and fluency grow over time." },
];

export default function AuthLayout({ children }: LayoutProps<"/">) {
  return (
    <main className="grid min-h-screen lg:grid-cols-2">
      <section className="relative hidden overflow-hidden bg-linear-to-br from-arctic-600 via-arctic-700 to-arctic-900 p-12 text-white lg:flex lg:flex-col">
        <div className="absolute -top-24 -right-24 size-96 rounded-full bg-arctic-400/30 blur-3xl" />
        <div className="absolute -bottom-32 -left-16 size-80 rounded-full bg-arctic-300/20 blur-3xl" />
        <Brand href="/login" inverted className="relative" />
        <div className="relative my-auto max-w-md">
          <h2 className="text-4xl leading-tight font-semibold tracking-tight">
            Speak English with confidence.
          </h2>
          <p className="mt-4 text-lg text-arctic-100">
            Practise real conversations whenever you like, then see exactly how to improve.
          </p>
          <ul className="mt-10 space-y-5">
            {FEATURES.map(({ icon: Icon, text }) => (
              <li key={text} className="flex items-start gap-4">
                <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-white/10 ring-1 ring-white/20">
                  <Icon className="size-5" />
                </span>
                <span className="pt-2 text-arctic-50">{text}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>
      <section className="flex flex-col items-center justify-center px-4 py-12">
        <Brand href="/login" className="mb-8 lg:hidden" />
        <div className="w-full max-w-sm">{children}</div>
      </section>
    </main>
  );
}
