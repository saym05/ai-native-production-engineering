import { useRef, useState, ViewTransition } from "react";
import type { ReactNode } from "react";
import { useI18n } from "../i18n/i18n";
import type { Listing } from "../api/client";
import { photosFor } from "../photos";
import { Disclosure } from "./Disclosure";

/** Only the lead photograph has a counterpart on the search page. */
function Shared({ name, children }: { name?: string; children: ReactNode }) {
  if (name === undefined) return <>{children}</>;
  return (
    <ViewTransition name={name} default="none" share="morph">
      {children}
    </ViewTransition>
  );
}

/** A mosaic on wide screens, a swipeable strip on phones, and a full-screen viewer. */
export function Gallery({ listing }: { listing: Listing }) {
  const { t } = useI18n();
  const photos = photosFor(listing);
  const dialog = useRef<HTMLDialogElement>(null);
  const [index, setIndex] = useState(0);
  // Which way the last step went, so the next photograph comes in from that side.
  const [dir, setDir] = useState<"next" | "prev" | undefined>();
  const current = photos[index] ?? photos[0];

  function open(i: number) {
    setIndex(i);
    setDir(undefined);
    dialog.current?.showModal();
  }
  function step(by: number) {
    setDir(by > 0 ? "next" : "prev");
    setIndex((i) => (i + by + photos.length) % photos.length);
  }

  return (
    <div className="gallery">
      <ul className="mosaic">
        {photos.map((photo, i) => (
          <li key={`${String(i)}-${photo.name}`}>
            <button
              type="button"
              className="shot-button"
              aria-label={`${t("gallery.view")}: ${t(`gallery.${photo.room}`)}`}
              onClick={() => {
                open(i);
              }}
            >
              <Shared name={i === 0 ? `photo-${listing.id}` : undefined}>
              <img
                src={photo.src}
                srcSet={photo.srcSet}
                sizes={i === 0 ? "(max-width: 700px) 90vw, 640px" : "(max-width: 700px) 90vw, 320px"}
                alt=""
                width="1400"
                height="933"
                loading={i === 0 ? "eager" : "lazy"}
                fetchPriority={i === 0 ? "high" : "auto"}
                decoding="async"
              />
              </Shared>
            </button>
          </li>
        ))}
      </ul>
      <Disclosure photos={t("gallery.note")} />
      <dialog
        ref={dialog}
        className="viewer"
        data-step={dir}
        aria-label={t("gallery.title")}
        onKeyDown={(e) => {
          if (e.key === "ArrowRight") step(1);
          if (e.key === "ArrowLeft") step(-1);
        }}
      >
        {current ? (
          <figure key={current.name}>
            <img src={current.src} alt={`${t("art.tag")}: ${t(`gallery.${current.room}`)}`} />
            <figcaption aria-live="polite">
              {t(`gallery.${current.room}`)} ({index + 1}/{photos.length}). {t("art.tag")}.
            </figcaption>
          </figure>
        ) : null}
        <div className="viewer-controls">
          <button
            type="button"
            className="secondary"
            onClick={() => {
              step(-1);
            }}
          >
            {t("gallery.prev")}
          </button>
          <button
            type="button"
            className="secondary"
            onClick={() => {
              step(1);
            }}
          >
            {t("gallery.next")}
          </button>
          <button type="button" onClick={() => dialog.current?.close()}>
            {t("gallery.close")}
          </button>
        </div>
      </dialog>
    </div>
  );
}
