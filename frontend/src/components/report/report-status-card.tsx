import { LoaderCircleIcon } from "lucide-react";
import Link from "next/link";

import { AutoRefresh } from "@/components/app/auto-refresh";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";

type ReportStatusCardProps = {
  title: string;
  description: string;
  waiting?: boolean;
  link?: { href: string; label: string };
};

export function ReportStatusCard({ title, description, waiting = false, link }: ReportStatusCardProps) {
  return (
    <Card className="mx-auto max-w-xl">
      {waiting && <AutoRefresh />}
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          {waiting && <LoaderCircleIcon className="size-4 animate-spin text-muted-foreground" />}
          {title}
        </CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      {link && (
        <CardFooter>
          <Button variant="outline" asChild>
            <Link href={link.href}>{link.label}</Link>
          </Button>
        </CardFooter>
      )}
    </Card>
  );
}
