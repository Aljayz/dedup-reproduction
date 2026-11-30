= CURRICULUM VITAE
#linebreak()
#[
  #set text(size: 9.6pt)
  #set par(leading: 0.96em, spacing: 0.58em, justify: false)
  #v(2pt)

  #grid(
    columns: (1fr, auto),
    column-gutter: 16pt,
    align: (left + top, right + top),
    [
      #text(size: 19pt, weight: "bold")[Albert Jay B. Rosique]
      #v(6pt)
      #text(size: 9.4pt)[
        Kalilintad, Brgy. Rapasun, MSU, Marawi City, Philippines \
        Home address: Purok 2, Poblacion, Trento, Agusan del Sur, Philippines \
        Mobile: +63 9686 666 783 \
        Email: #text("rosique.ab288@s.msumain.edu.ph") \
        #h(29pt)#text("albertjaybarororosiqe@gmail.com")
      ]
    ],
    [
      #image("CV/profile.jpg", width: 1.15in)
    ],
  )

  #v(4pt)
  #line(length: 100%, stroke: 0.6pt + luma(90))
  #v(2pt)

  #let sec(title) = block(above: 11pt, below: 4pt)[
    #text(size: 10.8pt, weight: "bold", tracking: 0.8pt)[#upper(title)]
    #v(-3pt)
    #line(length: 100%, stroke: 0.4pt + luma(170))
  ]

  #let entry(head, where, when) = block(below: 4.5pt)[
    #text(weight: "bold")[#head] \
    #text(style: "italic")[#where] #h(1fr) #box[#when]
  ]

  #sec[Profile]
  A _Cum Laude_ Computer Science graduate of Mindanao State University — Main Campus,
  working on parallel and distributed systems. This thesis applies Pthreads and MPI to
  object-store deduplication.

  #sec[Educational Background]
  #entry(
    [Bachelor of Science in Computer Science, _Cum Laude_],
    [Mindanao State University — Main Campus, Marawi City, Philippines],
    [July 2026],
  )
  Undergraduate thesis: *A Hybrid Pthreads-MPI Framework for Optimizing Data Deduplication
  in a Cloud Storage System*, advised by Prof. Janice F. Wade, MSCS, with Prof. Llewelyn
  A. Elcana, MSCS (CAR), as co-adviser.

  #sec[Technical Skills]
  #grid(
    columns: (auto, 1fr),
    column-gutter: 10pt,
    row-gutter: 6pt,
    align: (left + top, left + top),
    [*Languages*], [C++, Python, JavaScript, TypeScript, HTML/CSS, Typst],
    [*Frameworks*], [Vue.js, Quasar, Next.js, React, TailwindCSS],
    [*Data*], [Firebase, PostgreSQL],
    [*Systems*], [Pthreads and MPI, SHA-256 pipelines, fixed-size chunking, index structures],
    [*Interests*], [data deduplication, parallel and distributed computing, cloud object storage, artificial intelligence, web and mobile development],
  )

  #sec[Professional Experience]
  #entry(
    [Frontend Developer and UI/UX Design Intern],
    [International Cloud Computing Inc. (CCCI) — 24F Stock Exchange Market Tower One,
      Bonifacio High Street, 5th Avenue corner 28th Street, BGC, Taguig City],
    [23 June – 25 July 2025],
  )
  Interface design and frontend implementation for the company's cloud platform.

  #sec[Leadership and Service]
  #grid(
    columns: (1fr, auto),
    column-gutter: 10pt,
    row-gutter: 8pt,
    align: (left + top, right + top),
    [
      *Public Relations Manager*, Department of Computing Science
    ], [AY 2023–2024],
    [
      *Deputy Minister of Academic Affairs*, Bytes Student Council
    ], [AY 2024–2025],
  )

  #sec[Awards and Recognition]
  #grid(
    columns: (1fr, auto),
    column-gutter: 10pt,
    row-gutter: 9.5pt,
    align: (left + top, right + top),
    [*Cum Laude*, Mindanao State University — Main Campus, Marawi City], [July 2026],
    [*3rd Runner-Up (Top 20)*, AWS Student Builder Innovation Cup], [June 2026],
    [*Third Place*, Ranaw Tech-Solve Hackathon], [July 2026],
    [*Champion*, CICS Kasadyà Programming Contest, MSU — Marawi City], [2024],
    [*Third Place*, Cyber Ex Capture-the-Flag, Phil. Army 1st Infantry Division], [1st Sem AY 2025–2026],
  )

  #sec[Languages]
  English (fluent) · Filipino (native)

  #sec[Career Goal]
  To practise as a professional software engineer, or to continue this line of work as
  a university professor.

]
