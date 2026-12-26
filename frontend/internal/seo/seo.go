// Package seo holds small helpers that keep page tags and headings tidy.
package seo

import (
	"fmt"
	"html"
	"regexp"
	"strings"
)

const (
	maxTitleLength       = 60
	maxDescriptionLength = 160
	shortBrand           = " | Free DevTools"

	// DefaultShareImage is shown on social sites when a page has no image of its own.
	DefaultShareImage = "https://hexmos.com/freedevtools/public/site-banner.png"
)

// Longest first, so the full brand text is removed in one go.
var brandSuffixes = []string{
	" | Online Free DevTools by Hexmos | No Registration Required",
	" | Online Free DevTools by Hexmos",
	" | Free DevTools by Hexmos",
	" | Online Free DevTools",
}

var (
	h1OpenTag    = regexp.MustCompile(`(?i)<h1(\s|>)`)
	h1CloseTag   = regexp.MustCompile(`(?i)</h1\s*>`)
	documentHead = regexp.MustCompile(`(?is)^\s*(?:<!doctype[^>]*>|` + "```html" + `|<html[^>]*>|\s)*<head[^>]*>.*?</head>\s*(?:<body[^>]*>)?`)
	documentTail = regexp.MustCompile("(?is)</body>\\s*</html>\\s*(?:```)?\\s*$")
)

// FitTitle shortens the brand text of a long title and never cuts the page's own words.
// Some stored titles contain codes like &amp;, so those are turned back into text first.
func FitTitle(title string) string {
	title = html.UnescapeString(title)
	if len([]rune(title)) <= maxTitleLength {
		return title
	}
	for _, suffix := range brandSuffixes {
		base, found := strings.CutSuffix(title, suffix)
		if !found {
			continue
		}
		if len([]rune(base+shortBrand)) <= maxTitleLength {
			return base + shortBrand
		}
		return base
	}
	return title
}

// FitDescription cuts a long description at the last full word that fits.
func FitDescription(description string) string {
	description = html.UnescapeString(description)
	runes := []rune(description)
	if len(runes) <= maxDescriptionLength {
		return description
	}
	cut := string(runes[:maxDescriptionLength-1])
	if i := strings.LastIndex(cut, " "); i > 0 {
		cut = cut[:i]
	}
	return strings.TrimRight(cut, " ,.;:-–") + "…"
}

// CleanContent prepares stored HTML to sit inside a page that already has a head and an H1.
func CleanContent(content string) string {
	if loc := documentHead.FindStringIndex(content); loc != nil {
		content = closeOpenTags(documentTail.ReplaceAllString(content[loc[1]:], ""))
	}
	content = h1OpenTag.ReplaceAllString(content, "<h2$1")
	return h1CloseTag.ReplaceAllString(content, "</h2>")
}

// closeOpenTags ends code blocks and boxes that were cut off when the page was saved.
// Without this, their styling leaks into the rest of the page.
func closeOpenTags(content string) string {
	for _, tag := range []string{"code", "pre", "div"} {
		open := strings.Count(content, "<"+tag+">") + strings.Count(content, "<"+tag+" ")
		if missing := open - strings.Count(content, "</"+tag+">"); missing > 0 {
			content += strings.Repeat("</"+tag+">", missing)
		}
	}
	return content
}

// PagedURL gives page 2 and later of a list their own address.
func PagedURL(base string, page int) string {
	if page <= 1 {
		return base
	}
	return fmt.Sprintf("%s%d/", base, page)
}

// PagedTitle adds the page number before the brand, so list pages do not share one title.
func PagedTitle(title string, page int) string {
	if page <= 1 {
		return title
	}
	name, brand, found := strings.Cut(title, " | ")
	name = fmt.Sprintf("%s - Page %d", name, page)
	if found {
		return name + " | " + brand
	}
	return name
}
