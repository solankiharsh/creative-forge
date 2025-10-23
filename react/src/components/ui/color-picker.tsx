import { ChromePicker, CirclePicker } from "react-color";
import { useState } from "react";

interface ColorPickerProps {
    value: string;
    onChange: (value: string) => void;
    label?: string;
    showHexInput?: boolean;
};

export const ColorPicker = ({
    value,
    onChange,
    label,
    showHexInput = true
}: ColorPickerProps) => {
    const [showPicker, setShowPicker] = useState(false);

    const colors = [
        "#f44336", // red
        "#e91e63", // pink
        "#9c27b0", // purple
        "#673ab7", // deep purple
        "#3f51b5", // indigo
        "#2196f3", // blue
        "#03a9f4", // light blue
        "#00bcd4", // cyan
        "#009688", // teal
        "#4caf50", // green
        "#8bc34a", // light green
        "#cddc39", // lime
        "#ffeb3b", // yellow
        "#ffc107", // amber
        "#ff9800", // orange
        "#ff5722", // deep orange
        "#795548", // brown
        "#607d8b", // blue grey
        "transparent",
    ];

    const rgbaObjectToString = (rgba: any) => {
        if (rgba === "transparent") {
            return `rgba(0,0,0,0)`;
        }
        const alpha = rgba.a === undefined ? 1 : rgba.a;
        return `rgba(${rgba.r}, ${rgba.g}, ${rgba.b}, ${alpha})`;
    };

    return (
        <div className="w-full space-y-3">
            {label && (
                <label className="text-xs text-gray-600">{label}</label>
            )}

            <div className="flex items-center gap-2">
                <button
                    onClick={() => setShowPicker(!showPicker)}
                    className="w-8 h-8 rounded border border-gray-300"
                    style={{ backgroundColor: value }}
                />
                {showHexInput && (
                    <input
                        type="text"
                        value={value}
                        onChange={(e) => onChange(e.target.value)}
                        className="flex-1 px-2 py-1 text-xs border border-gray-300 rounded"
                        placeholder="#000000"
                    />
                )}
            </div>

            {showPicker && (
                <div className="space-y-3">
                    <ChromePicker
                        color={value}
                        onChange={(color) => {
                            const formattedValue = rgbaObjectToString(color.rgb);
                            onChange(formattedValue);
                        }}
                        className="border rounded-lg"
                    />
                    <CirclePicker
                        color={value}
                        colors={colors}
                        onChangeComplete={(color) => {
                            const formattedValue = rgbaObjectToString(color.rgb);
                            onChange(formattedValue);
                        }}
                    />
                </div>
            )}
        </div>
    );
};
