/** Typed access to settings. A missing value fails at once, with its name. */
export function required(name: string): string {
  const value = process.env[name];
  if (!value) throw new Error(`Environment variable ${name} is not set`);
  return value;
}

export function optional(name: string, fallback: string): string {
  return process.env[name] || fallback;
}

/** Remote hosts must be approved explicitly, like in the migration scripts. */
export function guardedUrl(url: string): string {
  const host = new URL(url).hostname.toLowerCase().replace(/^\[|\]$/g, '');
  const loopback = host === 'localhost' || host.endsWith('.localhost') || host === '::1' || /^127(\.\d+){3}$/.test(host);
  const approved = (process.env.RFMIG_ALLOWED_HOSTS ?? '').toLowerCase().split(',');
  if (!loopback && !approved.includes(host)) {
    throw new Error(`Host ${host} is not approved. Set RFMIG_ALLOWED_HOSTS=${host} to run against it.`);
  }
  return url;
}
