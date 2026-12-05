"use client";

import { Button, Flex, Modal } from "antd";
import { SANSALE_LOOKS, SANSALE_THEMES } from "@/components/video/sansaleTemplates";

/** The ten ready-made looks of the Săn Sale template ("Mẫu 01…10"), as a dialog: a swatch of the colour set and its name.
 * `current` is the look in use (marked), `onPick` gets the look's number (1…10). */
export default function SansaleLookPicker({
  open,
  current,
  onPick,
  onClose,
}: {
  open: boolean;
  current?: string;
  onPick: (number: number) => void;
  onClose: () => void;
}) {
  return (
    <Modal open={open} title="Chọn mẫu video" footer={null} onCancel={onClose} data-testid="sansale-look-picker">
      <Flex wrap gap={8}>
        {SANSALE_LOOKS.map((item) => {
          const colours = SANSALE_THEMES[item.theme];
          return (
            <Button
              key={item.id}
              onClick={() => onPick(item.number)}
              style={{ height: "auto", minHeight: 44, flex: "1 1 160px", textAlign: "left", padding: 8 }}
              aria-pressed={current === item.id}
              data-testid="sansale-look"
            >
              <Flex align="center" gap={8}>
                <span
                  aria-hidden
                  style={{
                    width: 28,
                    height: 28,
                    borderRadius: 6,
                    background: `linear-gradient(135deg, ${colours.bg} 40%, ${colours.primary} 40% 70%, ${colours.secondary} 70%)`,
                    border: "1px solid #ccc",
                  }}
                />
                <span>
                  Mẫu {String(item.number).padStart(2, "0")} · {colours.name}
                </span>
              </Flex>
            </Button>
          );
        })}
      </Flex>
    </Modal>
  );
}
