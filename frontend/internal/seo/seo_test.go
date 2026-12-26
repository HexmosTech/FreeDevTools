package seo

import (
	"strings"
	"testing"
)

func TestFitTitle(t *testing.T) {
	long := "Free very-long-icon-name-with-many-words Vector SVG Icon Download"
	cases := map[string]string{
		"Request &amp; Response":                                             "Request & Response",
		"Short | Online Free DevTools by Hexmos":                             "Short | Online Free DevTools by Hexmos",
		"TLDR - Command Line Documentation | Online Free DevTools by Hexmos": "TLDR - Command Line Documentation | Free DevTools",
		long + " | Online Free DevTools by Hexmos":                           long,
		long: long,
	}
	for in, want := range cases {
		if got := FitTitle(in); got != want {
			t.Errorf("FitTitle(%q) = %q, want %q", in, got, want)
		}
	}
}

func TestFitDescription(t *testing.T) {
	if got := FitDescription("Short one."); got != "Short one." {
		t.Errorf("short description changed: %q", got)
	}
	got := FitDescription(strings.Repeat("émoji words ", 30))
	if n := len([]rune(got)); n > 160 {
		t.Errorf("still %d characters", n)
	}
	if !strings.HasSuffix(got, "…") || strings.HasSuffix(got, " …") {
		t.Errorf("bad ending: %q", got)
	}
}

func TestCleanContent(t *testing.T) {
	in := "<!DOCTYPE html>\n```html\n<!DOCTYPE html>\n<html lang=\"en\">\n<head><title>T</title><link rel=\"canonical\" href=\"https://example.com/x\"></head>\n<body class=\"a\">\n<h1 id=\"x\">T</h1><p>Hi</p></body>\n</html>\n```"
	if got, want := strings.TrimSpace(CleanContent(in)), `<h2 id="x">T</h2><p>Hi</p>`; got != want {
		t.Errorf("got %q, want %q", got, want)
	}
	cutOff := "<head></head><body><div class=\"a\"><pre><code>cut"
	if got, want := CleanContent(cutOff), `<div class="a"><pre><code>cut</code></pre></div>`; got != want {
		t.Errorf("got %q, want %q", got, want)
	}
	code := `<p>a</p><pre>&lt;h1&gt;&lt;head&gt;</pre>`
	if got := CleanContent(code); got != code {
		t.Errorf("code sample changed: %q", got)
	}
}

func TestPagedListPages(t *testing.T) {
	if got := PagedURL("https://x/c/", 1); got != "https://x/c/" {
		t.Errorf("page 1 address changed: %q", got)
	}
	if got := PagedURL("https://x/c/", 2); got != "https://x/c/2/" {
		t.Errorf("got %q", got)
	}
	if got := PagedTitle("Flag Icons | Brand", 1); got != "Flag Icons | Brand" {
		t.Errorf("page 1 title changed: %q", got)
	}
	if got := PagedTitle("Flag Icons | Brand", 2); got != "Flag Icons - Page 2 | Brand" {
		t.Errorf("got %q", got)
	}
	if got := PagedTitle("Flag Icons", 3); got != "Flag Icons - Page 3" {
		t.Errorf("got %q", got)
	}
}
