import { DateTime } from "luxon";

export type CalendarRange = { start: string; end: string };
export type TimedInterval = { starts: string; ends: string };
export type WeeklyOpening = TimedInterval & {
  resource_id: number;
  weekday: number;
};
type CalendarResource = { id: number; timezone: string };
type Interval = { start: DateTime; end: DateTime };
type Minutes = { from: number; to: number };

export const slotMinutes = 15;

export function calendarTime(minutes: number) {
  const hour = String(Math.floor(minutes / 60)).padStart(2, "0");
  return `${hour}:${String(minutes % 60).padStart(2, "0")}:00`;
}

function minutesOfDay(date: DateTime) {
  return date.hour * 60 + date.minute + date.second / 60;
}

function onDay(
  interval: Interval,
  day: DateTime,
  nextDay: DateTime,
): Minutes[] {
  if (interval.start >= nextDay || interval.end <= day) return [];
  return [
    {
      from:
        interval.start <= day
          ? 0
          : minutesOfDay(interval.start.setZone(day.zone)),
      to:
        interval.end >= nextDay
          ? 1440
          : minutesOfDay(interval.end.setZone(day.zone)),
    },
  ];
}

function parseInterval(interval: TimedInterval): Interval {
  return {
    start: DateTime.fromISO(interval.starts),
    end: DateTime.fromISO(interval.ends),
  };
}

export function scheduleHours(
  range: CalendarRange,
  zone: string,
  resources: CalendarResource[],
  openings: WeeklyOpening[],
  specialOpenings: TimedInterval[],
  appointments: TimedInterval[],
) {
  const start = DateTime.fromISO(range.start, { zone });
  const end = DateTime.fromISO(range.end, { zone });
  const attendance = specialOpenings.map(parseInterval);
  const booked = appointments.map(parseInterval);
  const zones = new Map(
    resources.map((resource) => [resource.id, resource.timezone]),
  );
  for (const opening of openings) {
    const resourceZone = zones.get(opening.resource_id);
    if (!resourceZone) continue;
    for (
      let day = start.setZone(resourceZone).startOf("day");
      day < end;
      day = day.plus({ days: 1 })
    ) {
      if (opening.weekday !== day.weekday - 1) continue;
      const date = day.toISODate();
      attendance.push({
        start: DateTime.fromISO(`${date}T${opening.starts}`, {
          zone: resourceZone,
        }),
        end: DateTime.fromISO(`${date}T${opening.ends}`, {
          zone: resourceZone,
        }),
      });
    }
  }

  const slots = new Set<number>();
  const businessHours = [];
  for (let day = start.startOf("day"); day < end; day = day.plus({ days: 1 })) {
    const nextDay = day.plus({ days: 1 });
    const hours = attendance.flatMap((interval) =>
      onDay(interval, day, nextDay),
    );
    for (const { from, to } of hours) {
      businessHours.push({
        daysOfWeek: [day.weekday % 7],
        startTime: calendarTime(Math.floor(from)),
        endTime: calendarTime(Math.ceil(to)),
      });
    }
    for (const { from, to } of [
      ...hours,
      ...booked.flatMap((interval) => onDay(interval, day, nextDay)),
    ]) {
      for (
        let minute = Math.floor(from / slotMinutes) * slotMinutes;
        minute < to;
        minute += slotMinutes
      ) {
        slots.add(minute);
      }
    }
  }
  const orderedSlots = [...slots].sort((a, b) => a - b);
  return {
    slots,
    first: orderedSlots[0] ?? 0,
    end: slots.size
      ? orderedSlots[orderedSlots.length - 1] + slotMinutes
      : slotMinutes,
    businessHours,
    isOpen(start: string, end?: string) {
      const from = DateTime.fromISO(start);
      const to = end ? DateTime.fromISO(end) : from.plus({ milliseconds: 1 });
      return attendance.some(
        (interval) => interval.start <= from && to <= interval.end,
      );
    },
    overlapsAttendance(interval: TimedInterval) {
      const { start, end } = parseInterval(interval);
      return attendance.some(
        (opening) => opening.start < end && start < opening.end,
      );
    },
  };
}
