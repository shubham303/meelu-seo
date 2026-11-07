const COUNTRY_NAMES = new Intl.DisplayNames(["en"], { type: "region" });

export function countryName(code: string | null | undefined): string {
  return code ? (COUNTRY_NAMES.of(code) ?? code) : "Unknown market";
}

export function marketLabel(
  markets: string[] | undefined,
  language: string | null | undefined,
): string {
  const country = markets?.[0];
  if (!country) return "Country not set";
  return language && language !== "en"
    ? `${countryName(country)} · ${language}`
    : countryName(country);
}
