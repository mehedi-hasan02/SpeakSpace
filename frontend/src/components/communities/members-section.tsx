"use client";

import { PencilIcon, Trash2Icon } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { addMember, deleteMember, updateMember } from "@/app/(app)/communities/actions";
import { MemberAvatar } from "@/components/app/member-avatar";
import { MemberForm } from "@/components/communities/member-form";
import { Stagger, StaggerItem } from "@/components/motion/stagger";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import type { Member } from "@/lib/api/types";
import { MAX_MEMBERS, MIN_MEMBERS } from "@/lib/validation/community";
import { voiceGender, voiceOptions } from "@/lib/voices";

type MembersSectionProps = {
  communityId: string;
  members: Member[];
  voices: string[];
};

function otherVoices(members: Member[], except?: Member): string[] {
  return members.filter((member) => member.id !== except?.id).map((member) => member.voice);
}

function EditMember({ member, members, voices }: { member: Member; members: Member[]; voices: string[] }) {
  const [open, setOpen] = useState(false);
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="outline" size="sm">
          <PencilIcon data-icon="inline-start" />
          Edit
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-xl">
        <DialogHeader>
          <DialogTitle>Edit {member.name}</DialogTitle>
          <DialogDescription>Changes apply from the next session.</DialogDescription>
        </DialogHeader>
        <MemberForm
          action={updateMember.bind(null, member.id)}
          voices={voiceOptions(voices, otherVoices(members, member))}
          member={member}
          submitLabel="Save member"
          onSaved={() => {
            setOpen(false);
            toast.success(`${member.name} saved.`);
          }}
        />
      </DialogContent>
    </Dialog>
  );
}

function RemoveMember({ member, lastNeeded }: { member: Member; lastNeeded: boolean }) {
  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <Button variant="destructive" size="sm">
          <Trash2Icon data-icon="inline-start" />
          Remove
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>Remove {member.name}?</AlertDialogTitle>
          <AlertDialogDescription>
            {lastNeeded
              ? `A session needs at least ${MIN_MEMBERS} members, so add another one before your next session.`
              : "Past sessions keep their transcripts."}
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel>Cancel</AlertDialogCancel>
          <form action={deleteMember.bind(null, member.id)}>
            <AlertDialogAction type="submit" variant="destructive">
              Remove
            </AlertDialogAction>
          </form>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  );
}

function AddMember({ communityId, members, voices }: MembersSectionProps) {
  const [round, setRound] = useState(0);
  return (
    <Card>
      <CardHeader>
        <CardTitle>Add a member</CardTitle>
        <CardDescription>Give them a role, a personality and a voice of their own.</CardDescription>
      </CardHeader>
      <CardContent>
        <MemberForm
          key={round}
          action={addMember.bind(null, communityId)}
          voices={voiceOptions(voices, otherVoices(members))}
          submitLabel="Add member"
          onSaved={() => {
            setRound((value) => value + 1);
            toast.success("Member added.");
          }}
        />
      </CardContent>
    </Card>
  );
}

export function MembersSection({ communityId, members, voices }: MembersSectionProps) {
  return (
    <section className="space-y-4">
      <div>
        <h2 className="text-lg font-semibold">AI members</h2>
        <p className="text-sm text-muted-foreground">
          {members.length} of {MAX_MEMBERS}. Sessions need at least {MIN_MEMBERS}.
        </p>
      </div>
      <Stagger className="grid gap-4 md:grid-cols-2">
        {members.map((member) => (
          <StaggerItem key={member.id}>
            <Card className="h-full">
              <CardHeader className="flex flex-row items-center gap-3">
                <MemberAvatar name={member.name} />
                <div>
                  <CardTitle>{member.name}</CardTitle>
                  <CardDescription>{member.role}</CardDescription>
                </div>
              </CardHeader>
              <CardContent className="space-y-3 text-sm">
                <p className="text-muted-foreground">{member.personality}</p>
                <Badge variant="secondary">
                  Voice: {member.voice} ({voiceGender(member.voice)})
                </Badge>
                <div className="flex gap-2 pt-1">
                  <EditMember member={member} members={members} voices={voices} />
                  <RemoveMember member={member} lastNeeded={members.length <= MIN_MEMBERS} />
                </div>
              </CardContent>
            </Card>
          </StaggerItem>
        ))}
      </Stagger>
      {members.length < MAX_MEMBERS && (
        <AddMember communityId={communityId} members={members} voices={voices} />
      )}
    </section>
  );
}
