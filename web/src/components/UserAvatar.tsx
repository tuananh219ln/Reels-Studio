import { Avatar } from "antd";
import { COLORS } from "@/app/theme";

/** A member's picture, or their initial when they have none (or it cannot load). */
export default function UserAvatar({
  initial,
  src,
  size = 32,
}: {
  initial: string;
  src?: string | null;
  size?: number;
}) {
  return (
    <Avatar
      size={size}
      src={src ?? undefined}
      style={{ background: COLORS.primaryBg, color: COLORS.primary, fontWeight: 600, flexShrink: 0 }}
    >
      {initial}
    </Avatar>
  );
}
