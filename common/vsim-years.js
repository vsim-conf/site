/*
 * VSIM conference years - the single list used by every page (archive strip + playlist button).
 *
 * One line per conference. The current conference has url "/".
 * When a year is archived, change its url from "/" to "/YYYY/" and add the new year on top with url "/".
 * playlist: full YouTube playlist URL, or null if there is none (then no button is shown).
 */
window.VSIM_YEARS = [
  { year: 2027, edition: "XX",    url: "/",         playlist: null },
  { year: 2026, edition: "XIX",   url: "/2026/",  playlist: "https://www.youtube.com/playlist?list=PLO1QUAqCkJ7U" },
  { year: 2025, edition: "XVIII", url: "/2025/",    playlist: "https://www.youtube.com/playlist?list=PLX9ryRl9v7BDIGfwRU57xHcAu0KdDu1Oi" },
  { year: 2024, edition: "XVII",  url: "/2024/",    playlist: "https://www.youtube.com/playlist?list=PLX9ryRl9v7BCWYTBnxet7VWx3P-TrNnfj" },
  { year: 2023, edition: "XVI",   url: "/2023/",    playlist: "https://www.youtube.com/playlist?list=PLX9ryRl9v7BAkwDyAZIWL2uvzkdF48SfH" },
  { year: 2022, edition: "XV",    url: "/2022/",    playlist: "https://www.youtube.com/playlist?list=PLX9ryRl9v7BBPwqPR8HBSzwUNNgyoEzNB" },
  { year: 2021, edition: "XIV",   url: "/2021/",    playlist: "https://www.youtube.com/playlist?list=PLX9ryRl9v7BCBG6R6xVVrL1n0lfRl_iG8" },
  { year: 2020, edition: "XIII",  url: "/2020/",    playlist: "https://www.youtube.com/playlist?list=PLX9ryRl9v7BALkKvdh0aNyP8SqS4F-zFK" },
  { year: 2019, edition: "XII",   url: "/2019/",    playlist: null },
  { year: 2018, edition: "XI",    url: "/2018/en/", playlist: null },
  { year: 2017, edition: "X",     url: "/2017/en/", playlist: null },
  { year: 2016, edition: "IX",    url: "/2016/en/", playlist: null },
  { year: 2015, edition: "VIII",  url: "/2015/en/", playlist: null },
  { year: 2014, edition: "VII",   url: "/2014/",    playlist: null },
  { year: 2013, edition: "VI",    url: "/2013/",    playlist: null },
  { year: 2012, edition: "V",     url: "/2012/",    playlist: null },
  { year: 2011, edition: "IV",    url: "/2011/",    playlist: null },
  { year: 2010, edition: "III",   url: "/2010/",    playlist: null },
  { year: 2009, edition: "II",    url: "/2009/",    playlist: null },
  { year: 2008, edition: "I",     url: "/2008/",    playlist: null }
];
