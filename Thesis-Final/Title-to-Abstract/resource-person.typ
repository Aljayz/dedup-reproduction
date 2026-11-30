= RESOURCE PERSON
\
#block(
  fill: rgb(248, 249, 250),
  radius: 4pt,
  inset: 8pt,
  table(
    columns: (1fr, 0.6fr, 1fr, 0.7fr),
    align: center + horizon,
    stroke: 0.5pt,
    
    // Header
    [*#text(weight: "bold")[Profile]*], 
    [*#text(weight: "bold")[Position]*], 
    [*#text(weight: "bold")[Name]*], 
    [*#text(weight: "bold")[Degree]*],
    
    // Data rows with cleaner spacing
    table.cell(inset: (top: 8pt, bottom: 8pt))[
      #[#image("Profile/Wade-crop.jpg", width: 1.5in, height: 1.5in, fit: "cover")]
    ],
    [Adviser],
    [Prof. Janice F. Wade],
    [MSCS],
    
    table.cell(inset: (top: 8pt, bottom: 8pt))[
      #[#image("Profile/Jojo-crop.jpg", width: 1.5in, height: 1.5in, fit: "cover")]
    ],
    [Co-Adviser],
    [Prof. Llewelyn A. Elcana],
    [MSCS (CAR)]
  )
)
