export function size(bytes) {
  const units = [[1024 ** 3, "GiB"], [1024 ** 2, "MiB"], [1024, "KiB"], [1, "B"]];
  const [scale, suffix] = units.find(([threshold]) => bytes >= threshold) || units.at(-1);
  return (bytes / scale).toFixed(scale === 1 ? 0 : 1) + " " + suffix;
}
