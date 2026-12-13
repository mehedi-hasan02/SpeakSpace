export function formText(formData: FormData, name: string): string {
  const value = formData.get(name);
  return typeof value === "string" ? value.trim() : "";
}

export function formList(formData: FormData, name: string): string[] {
  return formText(formData, name)
    .split(/[,\n]/)
    .map((item) => item.trim())
    .filter(Boolean);
}
