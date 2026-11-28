
#import "@preview/hydra:0.6.1": hydra

#let encyclopedia-part(title) = page(
  columns: 1,
  header: none,
  footer: none,
  align(center + horizon)[
    #metadata(none)<encyclopedia-part-divider>#text(title, font: "Charm", size: 44pt)
  ],
)

#let fantasy-encyclopedia(title: "", use-paper-texture: true, body) = {

  set page(paper: "a4", numbering: none, background:{image("cover.png", width: 100%)})

  align(horizon+center,text(title, font: "Charm", size: 60pt, fill: rgb("#cdb15b")))
  pagebreak()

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
      if use-paper-texture {
        place(top + left, image("paper_texture.jpg", width: 100%, height: 100%, fit: "cover"))
        place(top + left, rect(width: 100%, height: 100%, fill: rgb("#ffffffa8"), stroke: none))
      }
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
}
