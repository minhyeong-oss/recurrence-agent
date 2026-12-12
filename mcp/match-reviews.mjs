export function matchReviews(page, comments) {
  const sections = page.split(/^#{1,3}[ \t]+/m);
  const matched = [];
  const missing = [];
  for (let number = 1; number <= 10; number++) {
    const id = "LC-" + String(number).padStart(2, "0");
    const section = sections.filter(text => text.startsWith(id + " "));
    const rows = comments.filter(comment => new RegExp("\\b" + id + "\\b").test(comment.body)
      && section.length === 1 && section[0].includes("(" + comment.html_url + ")"));
    if (rows.length === 1) matched.push({ id, url: rows[0].html_url });
    else missing.push(id);
  }
  if (missing.length) throw Error("두 원본의 식별자와 리뷰 링크를 확인하세요. " + missing.join(", "));
  return matched;
}
