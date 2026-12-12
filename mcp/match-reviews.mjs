export function matchReviews(page, comments) {
  const sections = page.split(/^#{1,3}[ \t]+/m);
  const matched = [];
  const missing = [];
  const ids = new Set(Array.from({ length: 10 }, (_, i) => "LC-" + String(i + 1).padStart(2, "0")));
  for (const section of sections) {
    const id = section.match(/^(LC-\d+)\b/)?.[1];
    if (id) ids.add(id);
  }
  for (const id of ids) {
    const section = sections.filter(text => text.startsWith(id + " "));
    const rows = comments.filter(comment => new RegExp("\\b" + id + "\\b").test(comment.body)
      && section.length === 1 && section[0].includes("(" + comment.html_url + ")"));
    if (rows.length === 1) matched.push({ id, url: rows[0].html_url });
    else missing.push(id);
  }
  if (missing.length) throw Error("두 원본의 식별자와 리뷰 링크를 확인하세요. " + missing.join(", "));
  return matched;
}
