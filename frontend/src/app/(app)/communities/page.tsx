import type { Metadata } from "next";
import Link from "next/link";
import { Suspense } from "react";

import { PageHeader } from "@/components/app/page-header";
import { CommunityList } from "@/components/communities/community-list";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { backend } from "@/lib/api/server";
import type { Community } from "@/lib/api/types";

export const metadata: Metadata = { title: "Communities" };

async function Communities() {
  const communities = await backend<Community[]>("/communities");
  return <CommunityList communities={communities} />;
}

export default function CommunitiesPage() {
  return (
    <>
      <PageHeader
        title="Communities"
        description="The groups you practise with, and their AI members."
        actions={
          <Button asChild>
            <Link href="/communities/new">New community</Link>
          </Button>
        }
      />
      <Suspense fallback={<Skeleton className="h-48" />}>
        <Communities />
      </Suspense>
    </>
  );
}
