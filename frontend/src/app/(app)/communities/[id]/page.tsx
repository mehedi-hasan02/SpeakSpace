import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { Suspense } from "react";

import { updateCommunity } from "@/app/(app)/communities/actions";
import { PageHeader } from "@/components/app/page-header";
import { CommunityForm } from "@/components/communities/community-form";
import { DeleteCommunity } from "@/components/communities/delete-community";
import { MembersSection } from "@/components/communities/members-section";
import { StartFromCommunity } from "@/components/communities/start-from-community";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { backend, backendOrNull } from "@/lib/api/server";
import type { Community } from "@/lib/api/types";

export const metadata: Metadata = { title: "Community" };

async function CommunityEditor({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const [community, voices] = await Promise.all([
    backendOrNull<Community>(`/communities/${id}`),
    backend<string[]>("/voices", { auth: false }),
  ]);
  if (!community) {
    notFound();
  }
  return (
    <>
      <PageHeader
        title={community.name}
        description="Change how this community talks, and who is in it."
        actions={<StartFromCommunity community={community} />}
      />
      <div className="space-y-8">
        <Card>
          <CardHeader>
            <CardTitle>Community</CardTitle>
          </CardHeader>
          <CardContent>
            <CommunityForm
              action={updateCommunity.bind(null, community.id)}
              community={community}
              submitLabel="Save changes"
            />
          </CardContent>
        </Card>
        <MembersSection communityId={community.id} members={community.members} voices={voices} />
        <div className="border-t pt-6">
          <DeleteCommunity communityId={community.id} name={community.name} />
        </div>
      </div>
    </>
  );
}

export default function CommunityPage({ params }: PageProps<"/communities/[id]">) {
  return (
    <Suspense fallback={<Skeleton className="h-96" />}>
      <CommunityEditor params={params} />
    </Suspense>
  );
}
