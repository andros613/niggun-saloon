\version "2.24.4"



\header {
  title = "Niggun 028 - Ufaratzta"
  subtitle = "Jewish Folk Song"
  subsubtitle = "Transliteration Style: Tehillat Hashem English"
%   subsubtitle = "Transliteration Style: Modern Israeli"
  % subsubtitle = "Transliteration Style: ArtScroll Ashkenazi"
  arranger = "Arranged by Amichai Andy Rosenbaum | Kislev 5787 / November 2026 | v01 | B''H"
  copyright = "Licensed under CC BY-NC-SA 4.0"
}

upperA = \relative c' {
  \mark \markup { "A" }
  a8 fis' d d d d d d
  a8 fis' d d d d d d
  \break
  d d cis d e4. d8
  cis8 cis b cis d2
  \break
}

upperB = \relative c'' {
  \mark \markup { "B" }
  a8( fis g e fis) d d d
  d d cis d e2
  \break
  a8( fis g e fis) d d d
  e e d cis
}

endBOne = \relative c' {
  d2
}

endBTwo = \relative c' {
  d4. fis8
}

upperC = \relative c'' {
  \break
  \mark \markup { "C" }
  a4. fis8 a2
  a4 a a a
  \break
  a8 a b b a a fis d
  a'8 a b b a a fis d
  \break
}
  
upperD = \relative c'' {
  \mark \markup { "D" }
  g8 g4 g8 fis8 fis4 fis8
  e8 e4 e8 d( fis) a4
  \break
  g8 g4 g8 fis8 fis4 fis8
  e8 e fis e d2
}

% ======== %
% Sections %
% ======== %

sectionUpper = {
  \repeat volta 2 {
    \upperA
  }
  \repeat volta 2 {
    \upperB
    \alternative {
      \endBOne
      \endBTwo
    }
  }
  \upperC
  \repeat volta 2 {
    \upperD
  }
  \fine
}

% ===== %
% Parts %
% ===== %

myTempo = \tempo 4 = 120

upper = {
  \clef treble
  \key d \major
  \time 4/4
  \myTempo

  \sectionUpper
}

upperMidi = \upper

% ==== %
% Text %
% ==== %

textA = \lyricmode {
  u- fo̞- ratz- to̞
  u- fo̞- ratz- to̞
  u- fo̞- ratz- to̞
  u- fo̞- ratz- to̞
  yo̞- mo̞ vo̞- keid- mo̞
  tzo̞- fo- no̞- vo̞- neg- bo̞
}

textB = \lyricmode {
  u- fo̞- ratz- to̞
  yo̞- mo̞ vo̞- keid- mo̞
  u- fo̞- ratz- to̞-
  tz'fo- no̞- vo̞- neg- bo̞
}

textEndBTwo = \lyricmode {
  bo̞ a-
}

textC = \lyricmode {
  ha- a- ha-
  u- fo̞- ratz- to̞
  % (break)
  u- fo̞- ratz- to̞
  u- fo̞- ratz- to̞
  u- fo̞- ratz- to̞
  u- fo̞- ratz- to̞
  % (break)
  yo̞- mo̞ vo̞- keid- mo̞
  tzo̞- fo- no̞- vo̞- neg- bo̞
  yo̞- mo̞ vo̞- keid- mo̞
  tzo̞- fo- no̞- vo̞- neg- bo̞
}

% TODO: MI version

textAll = {
  \textA
  \textB
  \textEndBTwo
  \textC
}

textAllMI = {
  % TODO: MI version
}

% ====== %
% Staves %
% ====== %

bodyVoice = \new Voice = "body" \upper

bodyVoiceMidi = \new Voice = "body" \upperMidi

staffUpper = \new Staff = upper {
  \set Staff.midiInstrument = #"cello" \bodyVoice
}

staffUpperMidi = \new Staff = upper {
  \set Staff.midiInstrument = #"cello" \bodyVoiceMidi
}

staffLyrics = \new Lyrics \with {
  alignBelowContext = "upper"
  \override VerticalAxisGroup.remove-empty = ##t
} \lyricsto "body" {
  \textAll
%   \textAllMI
}

theScore = {
  \new PianoStaff <<
    \staffUpper
    \staffLyrics
  >>
}

theScoreMidi = {
  \new PianoStaff <<
    \staffUpperMidi
  >>
}

% \markup { \vspace #-2 }

\score {
  % \transpose c d {
    \theScore
  % }
  \layout {
    ragged-last = ##f
    \context {
      \Lyrics
      \override LyricText.font-name = #"Garamond"
    }
 }
}


\paper {
%   score-markup-spacing.bo̞sic-distance = #-3
%   system-system-spacing.bo̞sic-distance = #10
%   system-system-spacing.padding = #0.1
}

\score {
\unfoldRepeats {
  \transpose c' c  {
  \theScoreMidi
  }
}
  \midi {
  }
}

\markup {
  \line {
    \hspace #25
    \column {
      \line { And you shall gain strength }
      \vspace #0.5
      \line { westward and eastward }
      \vspace #0.5
      \line { and northward and southward }
      \vspace #0.5
    }
    \hspace #2
    \column {
      \right-align {
        \fontsize #1.5 {
          \line { וּפָרַצְתָּ }
          \vspace #0.5
          \line { וָקֵדְמָה יָמָּה }
          \vspace #0.5
          \line { וָנֶגְבָּה וְצָפֹנָה }
          \vspace #0.5
        }
      }
    }
  }
}

% TODO: words markup — generate with:
%   uv run --with fire python ../../tools/align_text.py words_en.txt words_he.txt
% and paste the output here.



% \markup {
%   \fill-line {
%     \line { \tiny "Text: TODO-source-url" }
%   }
% }
