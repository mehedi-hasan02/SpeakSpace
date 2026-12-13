import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import type { Community } from "@/lib/api/types";
import { COMMUNITY_TYPE_LABELS, ENGLISH_LEVEL_LABELS } from "@/lib/labels";

export function CommunityList({ communities }: { communities: Community[] }) {
  if (communities.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>No communities yet</CardTitle>
          <CardDescription>
            Start from a ready-made community like TechTalk, or build your own.
          </CardDescription>
        </CardHeader>
        <CardFooter>
          <Button asChild>
            <Link href="/communities/new">Create a community</Link>
          </Button>
        </CardFooter>
      </Card>
    );
  }
  return (
    <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
      {communities.map((community) => (
        <Card key={community.id} className="flex flex-col">
          <CardHeader>
            <CardTitle>{community.name}</CardTitle>
            <CardDescription className="line-clamp-2">
              {community.description ?? "No description."}
            </CardDescription>
          </CardHeader>
          <CardContent className="flex-1 space-y-3 text-sm">
            <div className="flex flex-wrap gap-2">
              <Badge variant="secondary">{COMMUNITY_TYPE_LABELS[community.community_type]}</Badge>
              <Badge variant="secondary">{ENGLISH_LEVEL_LABELS[community.english_level]}</Badge>
              <Badge variant="secondary">{community.session_minutes} minutes</Badge>
            </div>
            <p className="text-muted-foreground">
              {community.members.length
                ? community.members.map((member) => member.name).join(", ")
                : "No members yet"}
            </p>
          </CardContent>
          <CardFooter>
            <Button variant="outline" asChild>
              <Link href={`/communities/${community.id}`}>Open</Link>
            </Button>
          </CardFooter>
        </Card>
      ))}
    </div>
  );
}
