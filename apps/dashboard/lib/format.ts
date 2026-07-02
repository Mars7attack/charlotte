export function formatDateTime(value: Date | string | null | undefined): string {
  if (!value) {
    return "n/a";
  }

  const date = typeof value === "string" ? new Date(value) : value;
  return new Intl.DateTimeFormat("fr-FR", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

export function formatDuration(start?: Date | null, end?: Date | null): string {
  if (!start || !end) {
    return "n/a";
  }

  const delta = Math.max(0, end.getTime() - start.getTime());
  const seconds = Math.floor(delta / 1000);
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;

  if (minutes > 0) {
    return `${minutes}m ${remainingSeconds}s`;
  }

  return `${remainingSeconds}s`;
}

export function formatInteger(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return "n/a";
  }

  return new Intl.NumberFormat("fr-FR").format(value);
}

export function formatCurrency(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return "n/a";
  }

  return new Intl.NumberFormat("fr-FR", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 4,
    maximumFractionDigits: 4,
  }).format(value);
}
