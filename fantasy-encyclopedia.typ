
#import "@preview/hydra:0.6.1": hydra

#let encyclopedia-part(title, intro: []) = page(
  columns: 1,
  header: none,
  align(center + horizon)[
    #metadata(none)<encyclopedia-part-divider>#text(title, font: "Charm", size: 44pt)
    #if intro != [] [
      #v(1em)
      #block(width: 80%, align(left, intro))
    ]
  ],
)

#let unnumbered-page(body, background: none) = page(
  paper: "a4",
  columns: 1,
  fill: white,
  background: background,
  header: none,
  footer: none,
  numbering: none,
  body,
)

#let fantasy-encyclopedia(title: "", cover-title: auto, covers: true, use-paper-texture: true, body) = {
  let paper-background = if use-paper-texture {
    place(top + left, image("paper_texture.jpg", width: 100%, height: 100%, fit: "cover"))
    place(top + left, rect(width: 100%, height: 100%, fill: rgb("#ffffffa8"), stroke: none))
  }
  let cover-artwork = if covers { image("cover.png", width: 100%) }
  if covers {
    let front-title = if cover-title == auto { title } else { cover-title }
    unnumbered-page(
      align(center + horizon, text(front-title, font: "Charm", size: 60pt, fill: rgb("#cdb15b"))),
      background: cover-artwork,
    )
    unnumbered-page([], background: paper-background)
  }
  unnumbered-page(
    align(center + horizon, text(title, font: "Charm", size: 44pt, fill: black)),
    background: paper-background,
  )

  let border-color = if use-paper-texture { "#896c3c" } else { "#929292" }
  let border-svg = read("page_border.svg").replace("currentColor", border-color)
  let border = image(bytes(border-svg), width: 100%)

  set page(
    paper: "a4",
    header: context {
      let divider = query(selector(<encyclopedia-part-divider>).before(here())).last(default: none)
      let right-page = calc.odd(here().page())
      let running-title = hydra(
        1,
        skip-starting: false,
        use-last: right-page,
        prev-filter: (_, candidates) => divider == none
          or candidates.primary.prev.location().page() > divider.location().page(),
      )
      align(
        if right-page { right } else { left },
        text(emph(running-title), font: "Charm"),
      )
    },
    footer: context { 
            if calc.odd(here().page()) {              
              align(right, move(dx: 20pt, text(counter(page).display("1"), font: "Charm", size: 14pt)))
            } else {
              align(left,  {
                h(-20pt)
                text(counter(page).display("1"), font: "Charm",size: 14pt)
              }) 
            }            
          },      
    columns: 2,
    numbering: "1",
    background: context {
      paper-background
      if calc.odd(here().page()) { scale(x: -100%, border) } else { border }
    },
  )
  counter(page).update(1)

  


  set par(justify: true)
  set text(
    font: "Merriweather 24pt",
    size: 10pt,
  )
  set align(left)

  show heading.where(
    level: 1
  ): it => block(width: 100%)[
    #set align(left)
    #set text(20pt, weight: "bold",font:"Charm"    )
    #v(0.2em)
    #text(it.body)
    #v(0.1em)
  ]

  body
  if covers {
    // Any spacer inserted by the parity break uses the paper background alone.
    set page(columns: 1, fill: white, background: paper-background, header: none, footer: none, numbering: none)
    pagebreak(to: "even", weak: true)
    unnumbered-page([], background: cover-artwork)
  }
}
