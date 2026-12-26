package layouts

import "fdt-templ/internal/seo"

// BaseLayoutProps contains all properties needed for the base layout
// This struct is used by both templ templates and Go code
type BaseLayoutProps struct {
	Name            string
	Title           string
	Description     string
	Canonical       string
	Keywords        []string
	OgImage         string
	TwitterImage    string
	ShowHeader      bool
	DatePublished   string
	DateModified    string
	SoftwareVersion string
	Features        []string
	ThumbnailUrl    string
	ImgWidth        int
	ImgHeight       int
	EncodingFormat  string
	Path            string
	PageType        string
	Author          string
	License         string
	Category        string
	PartOf          string
	PartOfUrl       string
	TotalItems      int
	ItemsPerPage    int
	CurrentPage     int
	CommandName     string
	Platform        string
	CommandCategory string
	GithubUrl       string
	HideBanner      bool
}

// withSEODefaults trims long tags and adds the site banner when a page has no share image.
func withSEODefaults(props BaseLayoutProps) BaseLayoutProps {
	props.Title = seo.FitTitle(props.Title)
	props.Description = seo.FitDescription(props.Description)
	if props.OgImage == "" {
		props.OgImage = seo.DefaultShareImage
	}
	if props.TwitterImage == "" {
		props.TwitterImage = props.OgImage
	}
	return props
}
