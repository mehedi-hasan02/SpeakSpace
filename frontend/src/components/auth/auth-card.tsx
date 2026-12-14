import Link from "next/link";
import type { ReactNode } from "react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

type AuthCardProps = {
  title: string;
  description: string;
  footerText: string;
  footerLink: { href: string; label: string };
  children: ReactNode;
};

export function AuthCard({ title, description, footerText, footerLink, children }: AuthCardProps) {
  return (
    <>
      <Card className="shadow-lg shadow-arctic-900/5">
        <CardHeader>
          <CardTitle className="text-2xl tracking-tight">{title}</CardTitle>
          <CardDescription>{description}</CardDescription>
        </CardHeader>
        <CardContent>{children}</CardContent>
      </Card>
      <p className="mt-6 text-center text-sm text-muted-foreground">
        {footerText}{" "}
        <Link href={footerLink.href} className="font-medium text-primary hover:underline">
          {footerLink.label}
        </Link>
      </p>
    </>
  );
}
