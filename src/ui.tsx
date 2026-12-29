import * as D from "@radix-ui/react-dialog";
import { cva, type VariantProps } from "class-variance-authority";
import { twMerge } from "tailwind-merge";
import { X } from "lucide-react";
import type { ComponentProps, ReactNode } from "react";

const variants = cva(
  "inline-flex shrink-0 items-center justify-center gap-2 rounded-xl text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-55",
  {
    variants: {
      variant: {
        primary: "bg-pine text-white hover:bg-[#125449]",
        outline: "border border-line bg-white text-ink hover:bg-mist",
        ghost: "text-ink hover:bg-black/5",
        danger: "bg-[#ae3b35] text-white hover:bg-[#942c27]",
        cream: "bg-[#fcf8eb] text-[#143e35] hover:bg-white",
        glass: "bg-white/10 text-white border border-white/25 hover:bg-white/20",
      },
      size: { normal: "h-10 px-4", sm: "h-8 px-3 text-[13px]", icon: "size-9" },
    },
    defaultVariants: { variant: "outline", size: "normal" },
  },
);
export function Button({
  variant,
  size,
  className,
  ...props
}: ComponentProps<"button"> & VariantProps<typeof variants>) {
  return <button type="button" className={twMerge(variants({ variant, size }), className)} {...props} />;
}
export function Modal({ title, close, children }: { title: string; close: () => void; children: ReactNode }) {
  return (
    <D.Root
      open
      onOpenChange={(v) => {
        if (!v) close();
      }}
    >
      <D.Portal>
        <D.Overlay className="fixed inset-0 z-20 bg-[#102e2b]/30 backdrop-blur-xs" />
        <D.Content aria-describedby={undefined} className="modal">
          <div className="row mb-5">
            <D.Title className="grow text-xl font-semibold tracking-tight">{title}</D.Title>
            <D.Close asChild>
              <Button variant="ghost" size="icon" aria-label="Close">
                <X />
              </Button>
            </D.Close>
          </div>
          {children}
        </D.Content>
      </D.Portal>
    </D.Root>
  );
}
