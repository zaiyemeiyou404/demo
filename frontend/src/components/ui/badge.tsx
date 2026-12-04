import { cva, type VariantProps } from "class-variance-authority"
import * as React from "react"
import { cn } from "@/lib/utils"

const badgeVariants = cva("inline-flex items-center rounded-md px-1.5 py-0.5 text-[11px] font-medium", {
  variants: {
    tone: {
      neutral: "bg-paper-2 text-muted",
      blue: "bg-accent-soft text-accent",
      indigo: "bg-[#f4f3ff] text-indigo",
      teal: "bg-[#f0fdf9] text-teal",
      green: "bg-[#ecfdf3] text-green",
      orange: "bg-[#fffaeb] text-orange",
      rose: "bg-[#fef3f2] text-rose",
    },
  },
  defaultVariants: {
    tone: "neutral",
  },
})

function Badge({
  className,
  tone,
  ...props
}: React.ComponentProps<"span"> & VariantProps<typeof badgeVariants>) {
  return <span className={cn(badgeVariants({ tone }), className)} {...props} />
}

export { Badge, badgeVariants }
