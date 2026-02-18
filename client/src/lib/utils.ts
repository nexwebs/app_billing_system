import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export const focusRing = cn(
  "focus-visible:outline-none focus-visible:ring-2",
  "focus-visible:ring-ring focus-visible:ring-offset-2"
)

export const disabled = "disabled:pointer-events-none disabled:opacity-50"

/**
 * Detecta si un string es un UUID válido
 * Formato: xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
 */
export function isUUID(value: string): boolean {
  const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
  return uuidRegex.test(value);
}

/**
 * Detecta si un string es un RUC válido (11 dígitos numéricos)
 */
export function isRUC(value: string): boolean {
  const rucRegex = /^\d{11}$/;
  return rucRegex.test(value);
}

/**
 * Determina el tipo de identificador (UUID, RUC o TEXT)
 */
export function detectarTipoEmpresaId(value: string): 'UUID' | 'RUC' | 'TEXT' {
  if (isUUID(value)) return 'UUID';
  if (isRUC(value)) return 'RUC';
  return 'TEXT';
}
