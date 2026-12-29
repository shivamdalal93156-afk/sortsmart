import React from "react";
export default function Land() {
  return (
    <svg aria-hidden="true" viewBox="0 0 600 440" className="scene">
      <defs>
        <clipPath id="arch">
          <path d="M20 420V238C20 -60 580 -60 580 238V420Z" />
        </clipPath>
        <g id="palm">
          <path
            d="M0 0Q22 -85 3 -175"
            fill="none"
            stroke="#123d33"
            strokeWidth="9"
          />
          {[0, 50, 110, 175, 220, 290].map((r, i) => (
            <path
              key={i}
              transform={"translate(4 -172) rotate(" + r + ")"}
              d="M0 0Q18 -56 87 -17L56 -18L61 -14L41 -15L46 -10Q25 -14 0 0"
              fill="#123d33"
            />
          ))}
        </g>
      </defs>
      <g clipPath="url(#arch)">
        <path fill="#d9ebd5" d="M0 0h600v440H0z" />
        <circle cx="367" cy="123" r="59" fill="#ffbd69" />
        <path
          fill="#94bea5"
          d="M0 200L80 100 139 137 203 91 345 208 490 127 600 159V440H0Z"
        />
        <path
          fill="#488369"
          d="M0 108Q150 161 232 207T470 179L600 113V440H0Z"
        />
        <path fill="#bee579" d="M0 240Q140 200 320 239T600 191V440H0Z" />
        <path
          fill="#76caba"
          d="M200 236C670 242 5 307 450 348L600 440H52C-10 301 560 264 200 236"
        />
        <path
          fill="#1b5b43"
          d="M0 250Q130 242 199 310Q102 338 160 440H0ZM600 272Q450 255 322 327Q510 344 540 440H600Z"
        />
        <use href="#palm" transform="translate(93 322) scale(.8)" />
        <use href="#palm" transform="translate(500 318) scale(1.12)" />
        <use href="#palm" transform="translate(425 313) scale(.56)" />
        <path
          fill="#103e32"
          d="M0 307Q114 308 248 440H0ZM600 333Q475 336 410 440H600Z"
        />
        <path
          fill="none"
          stroke="#faffdf"
          strokeWidth="4"
          d="M232 316h46m-69 35h86m-44 42h108m-12-118h-26"
        />
      </g>
    </svg>
  );
}
