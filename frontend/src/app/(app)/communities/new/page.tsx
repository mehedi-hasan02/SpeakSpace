import type { Metadata } from "next";
import { Suspense } from "react";

import { createCommunity } from "@/app/(app)/communities/actions";
import { PageHeader } from "@/components/app/page-header";
import { CommunityForm } from "@/components/communities/community-form";
import { TemplatePicker } from "@/components/communities/template-picker";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { backend } from "@/lib/api/server";
import type { CommunityTemplate } from "@/lib/api/types";

export const metadata: Metadata = { title: "New community" };

async function Templates() {
  const templates = await backend<CommunityTemplate[]>("/community-templates", { auth: false });
  return <TemplatePicker templates={templates} />;
}

export default function NewCommunityPage() {
  return (
    <>
      <PageHeader
        title="New community"
        description="Pick a ready-made community, or describe your own and add members next."
      />
      <Tabs defaultValue="template">
        <TabsList>
          <TabsTrigger value="template">From a template</TabsTrigger>
          <TabsTrigger value="custom">Build your own</TabsTrigger>
        </TabsList>
        <TabsContent value="template" className="pt-4">
          <Suspense fallback={<Skeleton className="h-64" />}>
            <Templates />
          </Suspense>
        </TabsContent>
        <TabsContent value="custom" className="pt-4">
          <Card>
            <CardContent>
              <CommunityForm action={createCommunity} submitLabel="Create community" />
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </>
  );
}
