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

export interface DayEnd {
  // The day that ended, for example "2023-04-19".
  day: string;
  // The moment it ended: midnight at its end, for example "2023-04-20T00:00:00".
  midnight: string;
}

// The days that ended after one time and by another, in order.
export function daysEnded(from: string, to: string): DayEnd[] {
  const ends: DayEnd[] = [];
  const last = to.slice(0, 10);
  for (let day = from.slice(0, 10); day < last; ) {
    const next = nextDay(day);
    ends.push({ day, midnight: `${next}T00:00:00` });
    day = next;
  }
  return ends;
}

const DAY_MS = 24 * 60 * 60 * 1000;

// With fractions: 12 hours is half a day.
export function daysBetween(from: string, to: string): number {
  return (Date.parse(`${to}Z`) - Date.parse(`${from}Z`)) / DAY_MS;
}

export function nextDay(day: string): string {
  return new Date(Date.parse(`${day}T00:00:00Z`) + DAY_MS).toISOString().slice(0, 10);
}
