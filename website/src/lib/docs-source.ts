import { defineDocs } from "fumadocs-mdx/macro";
import { loader } from "fumadocs-core/source";

const docs = defineDocs({
  dir: "content/docs",
});

export const docsSource = loader({
  baseUrl: "/",
  source: docs.toFumadocsSource(),
});
