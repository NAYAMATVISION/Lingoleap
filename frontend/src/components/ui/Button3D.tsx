import type { ButtonHTMLAttributes } from "react";

type Props = ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "secondary" | "danger" };

export function Button3D({ variant = "primary", className = "", type = "button", ...rest }: Props) {
  return <button type={type} data-variant={variant} className={`btn3d ${className}`} {...rest} />;
}
