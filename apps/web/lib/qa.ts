/**
 * Whether this deployment serves evidence only, with generated answers off.
 *
 * Server-side only: GROUNDED_GENERATION_ENABLED is a runtime variable and is not
 * in the browser bundle. Client components receive the result as a prop.
 */
export function isQaDisabled(): boolean {
  return (
    process.env.NEXT_PUBLIC_QA_DISABLED === "true" ||
    process.env.GROUNDED_GENERATION_ENABLED === "false"
  );
}
