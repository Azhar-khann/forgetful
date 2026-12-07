// Simulated times are text such as "2023-10-09T07:00:00", with no time zone (spec
// sections 5 and 11). In that form, comparing two as text compares them as times.

export function isSimulatedTime(value: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$/.test(value)) return false;
  // Only a real date and time comes back unchanged: 2023-02-30 does not.
  const date = new Date(`${value}Z`);
  return !Number.isNaN(date.getTime()) && date.toISOString().slice(0, 19) === value;
}

// Postgres writes "2023-10-09 07:00:00".
export function fromPostgres(value: string): string {
  return value.replace(" ", "T");
}
