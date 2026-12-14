import { useRef, useState } from "react";
import { useI18n } from "../i18n/i18n";
import { photosFor } from "../photos";

/** A mosaic on wide screens, a swipeable strip on phones, and a full-screen viewer. */
export function Gallery({ listingId }: { listingId: number }) {
  const { t } = useI18n();
  const photos = photosFor(listingId);
  const dialog = useRef<HTMLDialogElement>(null);
  const [index, setIndex] = useState(0);
  const current = photos[index] ?? photos[0];

  function open(i: number) {
    setIndex(i);
    dialog.current?.showModal();
  }
  function step(by: number) {
    setIndex((i) => (i + by + photos.length) % photos.length);
  }

  return (
    <div className="gallery">
      <ul className="mosaic">
        {photos.map((photo, i) => (
          <li key={photo.name}>
            <button
              type="button"
              className="shot-button"
              aria-label={`${t("gallery.view")}: ${t(`gallery.${photo.room}`)}`}
              onClick={() => {
                open(i);
              }}
            >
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
            </button>
          </li>
        ))}
      </ul>
      <p className="gallery-note">
        <span className="art-tag">{t("art.tag")}</span> {t("gallery.note")}
      </p>
      <dialog
        ref={dialog}
        className="viewer"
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
