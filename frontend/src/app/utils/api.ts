import { supabase } from '../lib/supabase';

export function getStoredUserId(): string {
  if (!supabase) {
    throw new Error('Supabase authentication is not configured.');
  }

  for (let i = 0; i < window.localStorage.length; i++) {
    const key = window.localStorage.key(i);
    if (key && key.startsWith('sb-') && key.endsWith('-auth-token')) {
      try {
        const parsed = JSON.parse(window.localStorage.getItem(key) || '{}');
        if (typeof parsed.user?.id === 'string') {
          return parsed.user.id;
        }
      } catch {
        continue;
      }
    }
  }

  throw new Error('No signed-in Supabase user was found.');
}

export async function authFetch(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  if (!supabase) {
    throw new Error('Supabase authentication is not configured.');
  }

  const { data: { session }, error } = await supabase.auth.getSession();
  if (error) throw error;
  if (!session) throw new Error('Sign in is required to access this resource.');

  const headers = new Headers(init?.headers || {});
  headers.set('Authorization', `Bearer ${session.access_token}`);

  let finalInput = input;
  const apiBaseUrl = import.meta.env.VITE_API_URL;
  if (apiBaseUrl) {
    const cleanBaseUrl = apiBaseUrl.replace(/\/$/, '');
    if (typeof input === 'string' && input.startsWith('/')) {
      finalInput = `${cleanBaseUrl}${input}`;
    } else if (input instanceof URL && input.pathname.startsWith('/')) {
      finalInput = new URL(input.pathname + input.search + input.hash, cleanBaseUrl);
    }
  }

  return fetch(finalInput, {
    ...init,
    headers,
  });
}
