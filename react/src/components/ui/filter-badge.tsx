import * as React from "react"
import { cva, type VariantProps } from "class-variance-authority"
import { cn } from "@/lib/utils"
import { X } from "lucide-react"

const filterBadgeVariants = cva(
    "inline-flex items-center bg-background border border-border text-xs",
    {
        variants: {
            variant: {
                default: "rounded-md gap-x-2.5 py-1 pl-2.5 pr-1 text-muted-foreground",
                pill: "rounded-full gap-x-2.5 py-1 pl-2.5 pr-1 text-muted-foreground",
                avatar: "rounded-full gap-2 px-1 py-1 text-muted-foreground",
            },
        },
        defaultVariants: {
            variant: "default",
        },
    }
)

interface FilterBadgeProps
    extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof filterBadgeVariants> {
    label?: string
    value?: string
    avatar?: string
    children?: React.ReactNode
    onRemove?: () => void
    onClick?: (e: React.MouseEvent<HTMLSpanElement>) => void
}

export function FilterBadge({
    className,
    variant,
    label,
    value,
    avatar,
    children,
    onRemove,
    onClick,
    ...props
}: FilterBadgeProps) {
    if (variant === "avatar") {
        return (
            <span className={cn(filterBadgeVariants({ variant }), className)} {...props}>
                {avatar && (
                    <img
                        className="inline-block size-5 rounded-full"
                        src={avatar}
                        alt=""
                    />
                )}
                {children}
                {onRemove && (
                    <button
                        type="button"
                        onClick={onRemove}
                        className="flex size-5 items-center justify-center rounded-full text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                        aria-label="Remove"
                    >
                        <X className="size-4 shrink-0" aria-hidden={true} />
                    </button>
                )}
            </span>
        )
    }

    const handleClick = (e: React.MouseEvent<HTMLSpanElement>) => {
        // Only trigger onClick if clicking on the badge itself, not the remove button
        if (onRemove && (e.target as HTMLElement).closest('button')) {
            return
        }
        onClick?.(e)
    }

    return (
        <span
            className={cn(filterBadgeVariants({ variant }), className)}
            {...props}
            onClick={handleClick}
        >
            <span className="text-inherit">{label}</span>
            <span className="h-4 w-px bg-border" />
            <span className="font-medium text-inherit">
                {value}
            </span>
            {onRemove && (
                <button
                    type="button"
                    onClick={(e) => {
                        e.stopPropagation()
                        onRemove()
                    }}
                    className={cn(
                        "-ml-1.5 flex size-5 items-center justify-center text-muted-foreground hover:bg-muted hover:text-foreground transition-colors",
                        variant === "pill" ? "rounded-full" : "rounded"
                    )}
                    aria-label="Remove"
                >
                    <X className="size-4 shrink-0" aria-hidden={true} />
                </button>
            )}
        </span>
    )
}

