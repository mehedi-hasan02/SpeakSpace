import Link from "next/link";

import { AvatarStack } from "@/components/app/member-avatar";
import { HoverLift } from "@/components/motion/hover-lift";
import { Stagger, StaggerItem } from "@/components/motion/stagger";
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
    <Stagger className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
      {communities.map((community) => (
        <StaggerItem key={community.id}>
          <HoverLift className="h-full">
            <Card className="flex h-full flex-col">
              <CardHeader>
                <CardTitle>{community.name}</CardTitle>
                <CardDescription className="line-clamp-2">
                  {community.description ?? "No description."}
                </CardDescription>
              </CardHeader>
              <CardContent className="flex-1 space-y-3 text-sm">
                <div className="flex flex-wrap gap-2">
                  <Badge variant="secondary">
                    {COMMUNITY_TYPE_LABELS[community.community_type]}
                  </Badge>
                  <Badge variant="secondary">{ENGLISH_LEVEL_LABELS[community.english_level]}</Badge>
                  <Badge variant="secondary">{community.session_minutes} minutes</Badge>
                </div>
                <div className="flex items-center gap-3 text-muted-foreground">
                  {community.members.length > 0 && (
                    <AvatarStack names={community.members.map((member) => member.name)} />
                  )}
                  <p>
                    {community.members.length
                      ? community.members.map((member) => member.name).join(", ")
                      : "No members yet"}
                  </p>
                </div>
              </CardContent>
              <CardFooter>
                <Button variant="outline" asChild>
                  <Link href={`/communities/${community.id}`}>Open</Link>
                </Button>
              </CardFooter>
            </Card>
          </HoverLift>
        </StaggerItem>
      ))}
    </Stagger>
  );
}
