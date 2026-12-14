import { useState } from "react";
import { useI18n } from "../i18n/i18n";
import { cityPhoto, type CityPhoto } from "../photos";

/** The city's photograph behind a heading; a new city fades in over the old one. */
export function CityBackdrop({ city }: { city: string }) {
  const { t } = useI18n();
  const wanted = cityPhoto(city);
  // Each change adds a layer with a new number, so going back to a city fades in again. Two older
  // layers stay underneath in case the newest of them has not loaded yet.
  const [layers, setLayers] = useState<{ n: number; photo: CityPhoto }[]>([
    { n: 0, photo: wanted },
  ]);
  const top = layers[layers.length - 1];
  if (top && top.photo.name !== wanted.name) {
    setLayers([...layers.slice(-2), { n: top.n + 1, photo: wanted }]);
  }

  return (
    <>
      {layers.map(({ n, photo }) => (
        <img
          key={n}
          className={n === 0 ? "hero-photo" : "hero-photo city-in"}
          src={photo.src}
          srcSet={photo.srcSet}
          sizes="100vw"
          alt=""
          style={{ objectPosition: photo.focus }}
          fetchPriority="high"
          onLoad={(e) => {
            // A cached picture loads before its hidden state is ever drawn; draw it first.
            e.currentTarget.getBoundingClientRect();
            e.currentTarget.dataset.loaded = "1";
          }}
        />
      ))}
      {wanted.credit ? (
        <a className="photo-credit" href={wanted.credit.page} target="_blank" rel="noreferrer">
          {t("photo.by", { author: wanted.credit.author, license: wanted.credit.license })}
        </a>
      ) : null}
    </>
  );
}
