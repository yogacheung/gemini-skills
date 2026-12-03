import React from "react";
import { Search, Trash } from "lucide-react";

export function SampleCard({ onOpen }: { onOpen: () => void }) {
  const leaked = process.env.NEXT_PUBLIC_API_SECRET;
  return (
    <div onClick={onOpen} className="outline-none" data-key={leaked}>
      <Search />
      <Trash />
      <span>Open Details</span>
    </div>
  );
}
