import * as React from "react";
import { Check, ChevronsUpDown, Hash, Shield, Search, Volume2, Folder } from "lucide-react";
import { cn } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import {
    Command,
    CommandEmpty,
    CommandGroup,
    CommandInput,
    CommandItem,
    CommandList,
} from "@/components/ui/command";
import {
    Popover,
    PopoverContent,
    PopoverTrigger,
} from "@/components/ui/popover";

interface Option {
    id: string;
    name: string;
    color?: string;
    type?: string;
    category_name?: string | null;
    search_value?: string;
}

interface SearchableSelectProps {
    options: Option[];
    value: string;
    onChange: (value: string) => void;
    placeholder?: string;
    emptyText?: string;
    type?: "channel" | "role" | "voice" | "category";
    className?: string;
    disabled?: boolean;
}

export function SearchableSelect({
    options,
    value,
    onChange,
    placeholder = "Auswählen...",
    emptyText = "Nichts gefunden.",
    type = "channel",
    className,
    disabled = false,
}: SearchableSelectProps) {
    const [open, setOpen] = React.useState(false);

    const selectedOption = options.find((option) => option.id === value);

    return (
        <Popover open={open} onOpenChange={setOpen}>
            <PopoverTrigger asChild>
                <Button
                    variant="outline"
                    role="combobox"
                    aria-expanded={open}
                    disabled={disabled}
                    className={cn(
                        "w-full justify-between bg-[#0b0d12] border-white/[0.08] hover:bg-white/[0.04] hover:border-white/[0.14] text-white rounded-lg h-11 px-3.5 transition-colors focus-visible:ring-white/15 focus-visible:ring-offset-0",
                        className
                    )}
                >
                    <div className="flex items-center gap-2 min-w-0">
                        {selectedOption ? (
                            <>
                                {type === "channel" && <Hash className="w-4 h-4 text-primary/70 shrink-0" />}
                                {type === "voice" && <Volume2 className="w-4 h-4 text-primary/70 shrink-0" />}
                                {type === "category" && <Folder className="w-4 h-4 text-primary/70 shrink-0" />}
                                {type === "role" && (
                                    <div
                                        className="w-3 h-3 rounded-full shrink-0"
                                        style={{ backgroundColor: (selectedOption.color && selectedOption.color !== "#000000") ? selectedOption.color : "#99aab5" }}
                                    />
                                )}
                                <span className="truncate">{selectedOption.name}</span>
                                {selectedOption.type && (
                                    <span className="shrink-0 text-[10px] text-muted-foreground">
                                        {selectedOption.type}
                                    </span>
                                )}
                            </>
                        ) : (
                            <span className="text-muted-foreground">{placeholder}</span>
                        )}
                    </div>
                    <ChevronsUpDown className="ml-2 h-4 w-4 shrink-0 opacity-50" />
                </Button>
            </PopoverTrigger>
            <PopoverContent className="w-[var(--radix-popover-trigger-width)] p-0 bg-[#0b0d12] border-white/[0.08] shadow-xl shadow-black/30 rounded-xl overflow-hidden">
                <Command className="bg-transparent [&_[cmdk-input-wrapper]]:border-white/[0.07] [&_[cmdk-input-wrapper]_svg]:text-white/35 [&_[cmdk-input]]:text-white/90 [&_[cmdk-input]]:placeholder:text-white/35">
                    <CommandInput placeholder={`${placeholder} suchen...`} className="h-11 border-none focus:ring-0" />
                    <CommandList className="max-h-64 scrollbar-hidden">
                        <CommandEmpty className="py-6 text-center text-sm text-white/40">{emptyText}</CommandEmpty>
                        <CommandGroup>
                            {options.map((option) => (
                                <CommandItem
                                    key={option.id}
                                    value={[
                                        option.name,
                                        option.id,
                                        option.category_name,
                                        option.type,
                                        option.search_value,
                                    ].filter(Boolean).join(" ")}
                                    onSelect={() => {
                                        onChange(option.id === value ? "" : option.id);
                                        setOpen(false);
                                    }}
                                    className="flex items-center gap-2 px-3.5 py-2.5 rounded-lg mx-1 cursor-pointer hover:bg-white/[0.04] aria-selected:bg-white/[0.07] aria-selected:text-white transition-colors"
                                >
                                    <Check
                                        className={cn(
                                            "mr-2 h-4 w-4 text-primary transition-opacity",
                                            value === option.id ? "opacity-100" : "opacity-0"
                                        )}
                                    />
                                    {type === "channel" && <Hash className="w-4 h-4 text-primary/70 shrink-0" />}
                                    {type === "voice" && <Volume2 className="w-4 h-4 text-primary/70 shrink-0" />}
                                    {type === "category" && <Folder className="w-4 h-4 text-primary/70 shrink-0" />}
                                    {type === "role" && (
                                        <div
                                            className="w-3 h-3 rounded-full shrink-0"
                                            style={{ backgroundColor: (option.color && option.color !== "#000000") ? option.color : "#99aab5" }}
                                        />
                                    )}
                                    <span className="min-w-0 flex-1 truncate text-white/85">{option.name}</span>
                                    {option.category_name && (
                                        <span className="max-w-24 truncate text-[10px] text-white/35">
                                            {option.category_name}
                                        </span>
                                    )}
                                    {option.type && (
                                        <span className="shrink-0 text-[10px] text-white/35">
                                            {option.type}
                                        </span>
                                    )}
                                </CommandItem>
                            ))}
                        </CommandGroup>
                    </CommandList>
                </Command>
            </PopoverContent>
        </Popover>
    );
}
