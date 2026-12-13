import type { InputHTMLAttributes } from "react";

type TextFieldProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  name: string;
};

export function TextField({ label, name, ...input }: TextFieldProps) {
  return (
    <label htmlFor={name} className="block text-sm font-medium text-slate-700">
      {label}
      <input
        id={name}
        name={name}
        className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900 shadow-sm outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-200"
        {...input}
      />
    </label>
  );
}
