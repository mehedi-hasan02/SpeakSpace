import { CheckIcon, SparklesIcon } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

type NextStepsProps = {
  strengths: string[];
  nextSteps: string[];
};

function TipList({ items, icon }: { items: string[]; icon: React.ReactNode }) {
  return (
    <ul className="space-y-2 text-sm">
      {items.map((item) => (
        <li key={item} className="flex gap-2">
          <span className="mt-0.5 text-primary">{icon}</span>
          {item}
        </li>
      ))}
    </ul>
  );
}

export function NextSteps({ strengths, nextSteps }: NextStepsProps) {
  const sections = [
    { title: "What went well", items: strengths, icon: <CheckIcon className="size-4" /> },
    { title: "Practise next", items: nextSteps, icon: <SparklesIcon className="size-4" /> },
  ].filter((section) => section.items.length > 0);
  if (sections.length === 0) {
    return null;
  }
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {sections.map((section) => (
        <Card key={section.title}>
          <CardHeader>
            <CardTitle>{section.title}</CardTitle>
          </CardHeader>
          <CardContent>
            <TipList items={section.items} icon={section.icon} />
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
