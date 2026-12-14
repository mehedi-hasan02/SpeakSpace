import { LoaderCircleIcon } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import { AutoRefresh } from "@/components/app/auto-refresh";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

type ReportStatusCardProps = {
  title: string;
  description: string;
  waiting?: boolean;
  action?: ReactNode;
  link?: { href: string; label: string };
};

export function ReportStatusCard({
  title,
  description,
  waiting = false,
  action,
  link,
}: ReportStatusCardProps) {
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
      {action && <CardContent>{action}</CardContent>}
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
