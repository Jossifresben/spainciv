/**
 * A one-time notice on phones: the atlas is best on a big screen, with a button to carry on.
 * Dismissing it is remembered in this browser (localStorage), so it shows on the first visit only.
 */

const KEY = "hexpana:mobile-notice";

/** Show the notice? Only on a phone-sized screen, and only until it has been dismissed once. */
export function shouldShowNotice(isMobile: boolean, stored: string | null): boolean {
  return isMobile && stored !== "dismissed";
}

export function setupMobileNotice(el: HTMLElement, button: HTMLButtonElement, isMobile: boolean): void {
  let stored: string | null = null;
  try {
    stored = localStorage.getItem(KEY);
  } catch {
    // storage blocked (private mode): show it, and simply forget the choice
  }
  if (!shouldShowNotice(isMobile, stored)) return;
  el.hidden = false;
  button.focus();
  const close = () => {
    el.hidden = true;
    try {
      localStorage.setItem(KEY, "dismissed");
    } catch {
      /* nothing to remember */
    }
  };
  button.addEventListener("click", close);
  el.addEventListener("keydown", (e) => { if (e.key === "Escape") close(); });
}
