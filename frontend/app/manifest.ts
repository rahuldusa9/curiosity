import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Curiosity — Personalized Knowledge Discovery",
    short_name: "Curiosity",
    description:
      "Discover meaningful educational concepts tailored to your evolving interests.",
    start_url: "/discover",
    display: "standalone",
    background_color: "#FAF7F2",
    theme_color: "#FAF7F2",
    orientation: "portrait",
    icons: [
      {
        src: "/icons/curiosity-icon.svg",
        sizes: "any",
        type: "image/svg+xml",
        purpose: "any",
      },
    ],
  };
}
