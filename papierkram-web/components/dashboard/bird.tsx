export function Bird({ size = 28 }: { size?: number }) {
  return (
    <svg viewBox="0 0 40 40" width={size} height={size} aria-hidden="true">
      <path d="M3 21.5 13 20l-3.5-4.5z" fill="#E9E2D5" stroke="#1A1714" strokeWidth="1.4" strokeLinejoin="round" />
      <path d="M8 22 24.5 19.5 33 13l-2.2 9.4L21 29z" fill="#FFFDF8" stroke="#1A1714" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M14 21.2 21.5 6.5l3 13z" fill="#F7F4EE" stroke="#1A1714" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M33 13l4.2 1.6-3.9 1.4" fill="#FFFDF8" stroke="#1A1714" strokeWidth="1.4" strokeLinejoin="round" />
      <path d="M24.5 19.5 21 29" stroke="#1A1714" strokeWidth="0.9" opacity=".45" />
      <circle cx="31" cy="15.6" r=".9" fill="#1A1714" />
      <circle cx="20.2" cy="17.4" r="2.1" fill="#ED1C24" />
    </svg>
  );
}
