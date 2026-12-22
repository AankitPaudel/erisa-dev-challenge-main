export const money = (dollars) => dollars.toLocaleString("en-US", { style: "currency", currency: "USD" });

export function shortDate(value) {
  if (!value) return "—";
  const [year, month, day] = value.slice(0, 10).split("-");
  return `${month}/${day}/${year}`;
}