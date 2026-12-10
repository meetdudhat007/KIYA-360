// Small helpers ported from Frappe's desk scripts (MIT), so values show the
// way the Frappe build showed them (DEC-066).

// frappe.utils.guess_colour (utils.js): an indicator colour from a status word.
export function guessColour(text: string | null | undefined) {
  if (!text) return "gray";
  const has = (words: string[]) => words.some((word) => text.includes(word));
  if (has(["Pending", "Review", "Medium", "Not Approved"])) return "orange";
  if (has(["Open", "Urgent", "High", "Failed", "Rejected", "Error"])) return "red";
  if (has(["Closed", "Finished", "Converted", "Completed", "Complete", "Confirmed", "Approved", "Yes", "Active", "Available", "Paid", "Success"]))
    return "green";
  if (has(["Submitted"])) return "blue";
  return "gray";
}

// frappe.get_abbr (common.js).
export function abbr(text: string | null | undefined, max = 2) {
  if (!text) return "";
  let out = "";
  for (const word of text.split(" ")) {
    if (out.length >= max) break;
    if (word.trim()) out += word.trim()[0];
  }
  return out || "?";
}

const PALETTE = ["orange", "pink", "blue", "green", "dark-green", "red", "yellow", "purple"];

// frappe.get_palette picks from an md5 of the name; any stable hash gives each
// person one fixed colour, which is what the avatar needs.
export function palette(text: string | null | undefined) {
  if (!text) return ["--gray-avatar-bg", "--gray-avatar-color0"];
  let hash = 0;
  for (const char of text) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  const colour = PALETTE[hash % 8];
  return [`--${colour}-avatar-bg`, `--${colour}-avatar-color`];
}

function parse(value: string | Date) {
  return value instanceof Date ? value : new Date(value);
}

// prettyDate (pretty_date.js), in its long and "mini" forms.
export function prettyDate(value: string | Date | null | undefined, mini = false) {
  if (!value) return "";
  const date = parse(value);
  const now = new Date();
  const diff = (now.getTime() - date.getTime()) / 1000;
  const today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const day = new Date(date.getFullYear(), date.getMonth(), date.getDate());
  const days = Math.floor((today.getTime() - day.getTime()) / 86400000);
  if (Number.isNaN(days) || days < 0) return "";
  if (mini) {
    if (days === 0) {
      if (diff < 60) return "now";
      if (diff < 3600) return `${Math.floor(diff / 60)} m`;
      return `${Math.floor(diff / 3600)} h`;
    }
    if (days < 7) return `${days} d`;
    if (days < 31) return `${Math.floor(days / 7)} w`;
    if (days < 365) return `${Math.floor(days / 30)} M`;
    return `${Math.floor(days / 365)} y`;
  }
  if (days === 0) {
    if (diff < 60) return "just now";
    if (diff < 120) return "1 minute ago";
    if (diff < 3600) return `${Math.floor(diff / 60)} minutes ago`;
    if (diff < 7200) return "1 hour ago";
    return `${Math.floor(diff / 3600)} hours ago`;
  }
  if (days === 1) return "yesterday";
  if (days < 7) return `${days} days ago`;
  if (days < 14) return "1 week ago";
  if (days < 31) return `${Math.floor(days / 7)} weeks ago`;
  if (days < 62) return "1 month ago";
  if (days < 365) return `${Math.floor(days / 30)} months ago`;
  if (days < 730) return "1 year ago";
  return `${Math.floor(days / 365)} years ago`;
}

const pad = (number: number) => String(number).padStart(2, "0");

// The system date format, dd-mm-yyyy (e.g. 31-10-2026, DEC-055).
export function userDate(value: string | null | undefined) {
  if (!value) return "";
  const [year, month, date] = value.slice(0, 10).split("-");
  return `${date}-${month}-${year}`;
}

export function userDatetime(value: string | Date | null | undefined) {
  if (!value) return "";
  const date = parse(value);
  return `${pad(date.getDate())}-${pad(date.getMonth() + 1)}-${date.getFullYear()} ${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`;
}

// Amounts in Indian grouping, as the Indian-company site formatted them.
export function formatNumber(value: unknown, decimals = 2) {
  const number = Number(value ?? 0);
  if (Number.isNaN(number)) return String(value ?? "");
  return number.toLocaleString("en-IN", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

export function formatCurrency(value: unknown, symbol = "₹") {
  return `${symbol} ${formatNumber(value)}`;
}
