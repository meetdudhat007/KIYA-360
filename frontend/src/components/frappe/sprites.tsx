"use client";

import { useEffect, useRef } from "react";

// Frappe's desk page fetches its icon sprites into a hidden #all-symbols so
// every <use href="#icon-..."> resolves (frappe/www/app.html).
const SPRITES = ["/assets/frappe/icons/timeless/icons.svg", "/assets/frappe/icons/espresso/icons.svg"];

export function Sprites() {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let live = true;
    Promise.all(SPRITES.map((path) => fetch(path).then((response) => response.text()))).then((svgs) => {
      if (live && box.current) box.current.innerHTML = svgs.join("");
    });
    return () => {
      live = false;
    };
  }, []);
  return <div id="all-symbols" ref={box} style={{ display: "none" }} />;
}
