<template>
  <main class="birthday-page">
    <section id="hero" class="birthday-hero">
      <div class="birthday-hero__visual" aria-hidden="true">
        <img src="/birthday/hero-candles.jpg" alt="" />
      </div>
      <div class="birthday-hero__veil" aria-hidden="true"></div>
      <div class="birthday-hero__glow birthday-hero__glow--aurora" aria-hidden="true"></div>
      <div class="birthday-hero__glow birthday-hero__glow--cyan" aria-hidden="true"></div>
      <div class="birthday-hero__glow birthday-hero__glow--blue" aria-hidden="true"></div>
      <span class="birthday-hero__spark birthday-hero__spark--one" aria-hidden="true"></span>
      <span class="birthday-hero__spark birthday-hero__spark--two" aria-hidden="true"></span>
      <span class="birthday-hero__spark birthday-hero__spark--three" aria-hidden="true"></span>

      <header class="birthday-topbar">
        <div class="birthday-topbar__brand">
          <span class="birthday-topbar__mark">C.B</span>
          <div>
            <p>Birthday Special</p>
            <strong>2026.04.23</strong>
          </div>
        </div>
        <button class="birthday-topbar__action" type="button" @click="scrollTo('moments')">
          进入祝福现场
        </button>
      </header>

      <div class="birthday-hero__inner">
        <p class="birthday-kicker">For Chenbin</p>
        <h1>陈滨<br />生日快乐</h1>
        <p class="birthday-hero__lead">
          把今晚的灯光、掌声和好运都推到最满格。愿你在 2026 年 4 月 23 日开启的新一岁，继续热烈，继续明亮，也继续做自己最喜欢的样子。
        </p>
        <div class="birthday-hero__actions">
          <button class="birthday-button" type="button" @click="scrollTo('wishes')">向下拆开祝福</button>
          <button class="birthday-link" type="button" @click="scrollTo('finale')">直达最终祝词</button>
        </div>
      </div>

      <div class="birthday-hero__signature">
        <span>Tomorrow belongs to your spotlight.</span>
        <strong>Make the wish louder.</strong>
      </div>
    </section>

    <section id="moments" class="birthday-manifesto">
      <div class="birthday-section-head">
        <p class="birthday-kicker">Party Mood</p>
        <h2>不是普通的一天，而是一场只属于陈滨的暗夜高光秀。</h2>
        <p class="birthday-section-head__copy">
          这页网站不讲复杂故事，只把最重要的三件事说清楚: 你值得被热烈庆祝，你值得被偏爱，你的新一岁值得比去年更闪。
        </p>
      </div>

      <div class="birthday-pillars">
        <article v-for="item in pillars" :key="item.index" class="birthday-pillar">
          <span>{{ item.index }}</span>
          <h3>{{ item.title }}</h3>
          <p>{{ item.description }}</p>
        </article>
      </div>

      <div class="birthday-marquee" aria-label="birthday words">
        <div class="birthday-marquee__track">
          <span v-for="(word, index) in marqueeLoop" :key="`${word}-${index}`">{{ word }}</span>
        </div>
      </div>
    </section>

    <section id="wishes" class="birthday-wishes">
      <div class="birthday-wishes__media">
        <div class="birthday-wishes__frame">
          <img src="/birthday/cake-detail.jpg" alt="生日蛋糕细节" />
          <div class="birthday-wishes__caption">
            <span>Wish Sequence</span>
            <strong>许愿，然后把愿望活成接下来 365 天的日常。</strong>
          </div>
        </div>
      </div>

      <div class="birthday-wishes__content">
        <p class="birthday-kicker">Birthday Notes</p>
        <article v-for="wish in wishes" :key="wish.label" class="birthday-wish">
          <span>{{ wish.label }}</span>
          <h3>{{ wish.title }}</h3>
          <p>{{ wish.text }}</p>
        </article>
      </div>
    </section>

    <section id="finale" class="birthday-finale">
      <p class="birthday-kicker birthday-kicker--center">Final Toast</p>
      <h2>愿接下来的每一天，都把惊喜和答案稳稳送到你面前。</h2>
      <p class="birthday-finale__copy">
        陈滨，生日快乐。愿你始终被真诚环绕，被幸运偏爱，被喜欢的事填满，也被自己的努力一次次照亮。
      </p>
      <div class="birthday-finale__actions">
        <button class="birthday-button birthday-button--light" type="button" @click="scrollTo('hero')">
          回到开场
        </button>
      </div>
      <p class="birthday-finale__signoff">Happy Birthday, Chenbin.</p>
      <div class="birthday-finale__name" aria-hidden="true">CHENBIN</div>
    </section>
  </main>
</template>

<script setup>
import { onBeforeUnmount, onMounted } from 'vue'

const pillars = [
  {
    index: '01',
    title: '热烈',
    description: '愿所有值得奔赴的人和事，都在新一岁里与你双向靠近。',
  },
  {
    index: '02',
    title: '明亮',
    description: '愿你的目标越来越清楚，所有努力都能被看见，也被兑现。',
  },
  {
    index: '03',
    title: '自由',
    description: '愿你把喜欢活成底气，把热爱活成方向，把日子过成自己想要的轮廓。',
  },
]

const marqueeWords = [
  '陈滨生日快乐',
  'HAPPY BIRTHDAY',
  'MAKE A WISH',
  'HIGH LIGHT NIGHT',
  '2026.04.23',
  'CHENBIN',
]

const marqueeLoop = [...marqueeWords, ...marqueeWords]

const wishes = [
  {
    label: '一愿',
    title: '好运持续加码',
    text: '从 2026 年 4 月 23 日开始，愿你遇见的都是顺路的风，握住的都是刚好的机会。',
  },
  {
    label: '二愿',
    title: '快乐永远在线',
    text: '愿你把生活过得有声有色，忙的时候有成就感，停下来的时候也能真心放松。',
  },
  {
    label: '三愿',
    title: '所想都能落地',
    text: '愿你想做的事不再只停留在脑海里，而是一件件被你稳稳做成，越做越漂亮。',
  },
]

let previousTitle = ''

function scrollTo(id) {
  const target = document.getElementById(id)
  target?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

onMounted(() => {
  previousTitle = document.title
  document.title = '陈滨生日快乐'
  document.body.classList.add('birthday-mode')
})

onBeforeUnmount(() => {
  document.title = previousTitle
  document.body.classList.remove('birthday-mode')
})
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600;700&family=Noto+Serif+SC:wght@500;700;900&family=Outfit:wght@300;400;500;600;700;800&display=swap');

.birthday-page {
  position: relative;
  overflow-x: clip;
  background:
    radial-gradient(circle at top, rgba(57, 215, 242, 0.12), transparent 28%),
    linear-gradient(180deg, #06080d 0%, #090d15 34%, #090b12 62%, #050608 100%);
  color: #EAF5FF;
  font-family: "Outfit", "PingFang SC", "Microsoft YaHei", sans-serif;
}

.birthday-page::before {
  content: "";
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  background-image:
    linear-gradient(rgba(255, 255, 255, 0.028) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.028) 1px, transparent 1px);
  background-size: 72px 72px;
  mask-image: linear-gradient(180deg, rgba(0, 0, 0, 0.48), transparent 88%);
}

.birthday-hero,
.birthday-manifesto,
.birthday-wishes,
.birthday-finale {
  position: relative;
  z-index: 1;
}

.birthday-hero {
  min-height: 100svh;
  padding: 28px clamp(20px, 4vw, 48px) 42px;
  display: grid;
  align-items: end;
}

.birthday-hero__visual,
.birthday-hero__veil,
.birthday-hero__glow,
.birthday-hero__spark {
  position: absolute;
}

.birthday-hero__visual {
  inset: 0;
  overflow: hidden;
}

.birthday-hero__visual img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  object-position: center center;
  transform: scale(1.08);
  animation: heroImageIn 1.8s cubic-bezier(0.22, 1, 0.36, 1) both;
}

.birthday-hero__veil {
  inset: 0;
  background:
    linear-gradient(90deg, rgba(4, 7, 12, 0.94) 0%, rgba(4, 7, 12, 0.7) 42%, rgba(4, 7, 12, 0.2) 72%, rgba(4, 7, 12, 0.78) 100%),
    linear-gradient(180deg, rgba(4, 7, 12, 0.18) 0%, rgba(4, 7, 12, 0.52) 100%);
}

.birthday-hero__glow {
  border-radius: 999px;
  filter: blur(90px);
  opacity: 0.8;
  mix-blend-mode: screen;
}

.birthday-hero__glow--aurora {
  top: 12%;
  left: 6%;
  width: 240px;
  height: 240px;
  background: rgba(57, 215, 242, 0.28);
  animation: drift 12s ease-in-out infinite alternate;
}

.birthday-hero__glow--cyan {
  right: 14%;
  bottom: 16%;
  width: 220px;
  height: 220px;
  background: rgba(57, 215, 242, 0.22);
  animation: drift 15s ease-in-out infinite alternate-reverse;
}

.birthday-hero__glow--blue {
  right: 8%;
  top: 12%;
  width: 160px;
  height: 160px;
  background: rgba(67, 141, 255, 0.2);
  animation: drift 11s ease-in-out infinite alternate;
}

.birthday-hero__spark {
  width: 6px;
  height: 6px;
  border-radius: 999px;
  background: #9BEAFF;
  box-shadow: 0 0 18px rgba(57, 215, 242, 0.85);
}

.birthday-hero__spark--one {
  top: 18%;
  left: 62%;
  animation: sparkle 3.6s ease-in-out infinite;
}

.birthday-hero__spark--two {
  top: 44%;
  right: 18%;
  animation: sparkle 4s ease-in-out infinite 0.6s;
}

.birthday-hero__spark--three {
  bottom: 28%;
  left: 18%;
  animation: sparkle 3.2s ease-in-out infinite 1.2s;
}

.birthday-topbar,
.birthday-hero__inner,
.birthday-hero__signature {
  position: relative;
  z-index: 2;
}

.birthday-topbar {
  position: absolute;
  inset: 0 clamp(20px, 4vw, 48px) auto;
  padding-top: 26px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
}

.birthday-topbar__brand {
  display: flex;
  align-items: center;
  gap: 14px;
}

.birthday-topbar__mark {
  width: 56px;
  height: 56px;
  display: grid;
  place-items: center;
  border-radius: 18px;
  border: 1px solid rgba(255, 255, 255, 0.14);
  background: rgba(255, 255, 255, 0.06);
  backdrop-filter: blur(18px);
  color: #9BEAFF;
  font-size: 1rem;
  font-weight: 700;
  letter-spacing: 0.24em;
}

.birthday-topbar__brand p,
.birthday-topbar__brand strong {
  margin: 0;
}

.birthday-topbar__brand p {
  color: rgba(255, 255, 255, 0.66);
  font-size: 0.8rem;
  letter-spacing: 0.22em;
  text-transform: uppercase;
}

.birthday-topbar__brand strong {
  font-size: 1rem;
  letter-spacing: 0.08em;
}

.birthday-topbar__action,
.birthday-button,
.birthday-link {
  border: 0;
  color: inherit;
}

.birthday-topbar__action {
  min-height: 46px;
  padding: 0 18px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(16px);
  color: #F7FCFF;
  font-weight: 600;
  letter-spacing: 0.04em;
  transition: transform 180ms ease, background 180ms ease;
}

.birthday-topbar__action:hover {
  transform: translateY(-1px);
  background: rgba(255, 255, 255, 0.12);
}

.birthday-hero__inner {
  width: min(780px, 100%);
  padding-top: 132px;
  animation: heroCopyIn 1s cubic-bezier(0.22, 1, 0.36, 1) both 0.24s;
}

.birthday-kicker {
  margin: 0 0 16px;
  color: #9BEAFF;
  font-size: 0.88rem;
  font-weight: 700;
  letter-spacing: 0.26em;
  text-transform: uppercase;
}

.birthday-kicker--center {
  text-align: center;
}

.birthday-hero h1 {
  margin: 0;
  max-width: 8ch;
  font-family: "Noto Serif SC", "Songti SC", serif;
  font-size: clamp(3.3rem, 10vw, 7rem);
  line-height: 0.98;
  letter-spacing: 0.02em;
  text-shadow: 0 16px 40px rgba(0, 0, 0, 0.38);
}

.birthday-hero__lead {
  margin: 26px 0 0;
  max-width: 34rem;
  color: rgba(234, 245, 255, 0.82);
  font-size: clamp(1rem, 2vw, 1.16rem);
  line-height: 1.85;
}

.birthday-hero__actions,
.birthday-finale__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
}

.birthday-hero__actions {
  margin-top: 32px;
}

.birthday-button {
  min-height: 56px;
  padding: 0 24px;
  border-radius: 999px;
  background: linear-gradient(135deg, #438DFF 0%, #39D7F2 100%);
  color: #F7FCFF;
  font-weight: 700;
  letter-spacing: 0.05em;
  box-shadow: 0 18px 40px rgba(57, 215, 242, 0.24);
  transition: transform 180ms ease, box-shadow 180ms ease, filter 180ms ease;
}

.birthday-button:hover,
.birthday-button--light:hover {
  transform: translateY(-2px);
  box-shadow: 0 22px 46px rgba(57, 215, 242, 0.26);
  filter: brightness(1.02);
}

.birthday-button--light {
  background: rgba(255, 255, 255, 0.92);
  color: #090d15;
  box-shadow: 0 16px 32px rgba(255, 255, 255, 0.16);
}

.birthday-link {
  min-height: 56px;
  padding: 0 8px;
  background: none;
  color: rgba(234, 245, 255, 0.92);
  font-weight: 600;
  letter-spacing: 0.04em;
  transition: opacity 180ms ease, transform 180ms ease;
}

.birthday-link:hover {
  opacity: 0.72;
  transform: translateY(-1px);
}

.birthday-hero__signature {
  width: min(320px, 100%);
  margin-left: auto;
  margin-top: 56px;
  padding-top: 22px;
  border-top: 1px solid rgba(255, 255, 255, 0.16);
  text-align: right;
  animation: heroCopyIn 1s cubic-bezier(0.22, 1, 0.36, 1) both 0.44s;
}

.birthday-hero__signature span,
.birthday-hero__signature strong {
  display: block;
}

.birthday-hero__signature span {
  color: rgba(255, 255, 255, 0.62);
  font-size: 0.86rem;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}

.birthday-hero__signature strong {
  margin-top: 10px;
  font-family: "Cormorant Garamond", serif;
  font-size: clamp(1.8rem, 4vw, 2.6rem);
  font-weight: 600;
}

.birthday-manifesto,
.birthday-finale {
  padding: clamp(84px, 10vw, 128px) clamp(20px, 4vw, 48px);
}

.birthday-section-head {
  max-width: 860px;
}

.birthday-section-head h2,
.birthday-finale h2 {
  margin: 0;
  font-family: "Noto Serif SC", "Songti SC", serif;
  font-size: clamp(2.1rem, 5vw, 4.4rem);
  line-height: 1.18;
  letter-spacing: 0.02em;
}

.birthday-section-head__copy,
.birthday-finale__copy {
  margin: 22px 0 0;
  max-width: 42rem;
  color: rgba(234, 245, 255, 0.74);
  font-size: 1.05rem;
  line-height: 1.85;
}

.birthday-pillars {
  margin-top: 56px;
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 24px;
}

.birthday-pillar {
  padding: 0 18px 0 0;
  border-right: 1px solid rgba(255, 255, 255, 0.12);
}

.birthday-pillar:last-child {
  border-right: 0;
}

.birthday-pillar span {
  color: rgba(57, 215, 242, 0.78);
  font-size: 0.86rem;
  letter-spacing: 0.22em;
}

.birthday-pillar h3 {
  margin: 18px 0 10px;
  font-size: clamp(1.8rem, 3vw, 2.8rem);
  line-height: 1.1;
}

.birthday-pillar p {
  margin: 0;
  max-width: 22rem;
  color: rgba(234, 245, 255, 0.68);
  line-height: 1.8;
}

.birthday-marquee {
  margin-top: 60px;
  overflow: hidden;
  padding: 20px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  -webkit-mask-image: linear-gradient(90deg, transparent 0, #000 6%, #000 94%, transparent 100%);
  mask-image: linear-gradient(90deg, transparent 0, #000 6%, #000 94%, transparent 100%);
}

.birthday-marquee__track {
  display: flex;
  width: max-content;
  gap: 18px;
  padding-right: 18px;
  animation: marquee 18s linear infinite;
}

.birthday-marquee span {
  flex: none;
  color: rgba(255, 255, 255, 0.2);
  font-size: clamp(1.5rem, 5vw, 3.8rem);
  font-weight: 700;
  letter-spacing: 0.08em;
  white-space: nowrap;
}

.birthday-wishes {
  display: grid;
  grid-template-columns: minmax(0, 0.9fr) minmax(0, 1.1fr);
  gap: clamp(28px, 4vw, 64px);
  padding: clamp(28px, 4vw, 48px) clamp(20px, 4vw, 48px) clamp(88px, 10vw, 128px);
}

.birthday-wishes__media {
  position: relative;
}

.birthday-wishes__frame {
  position: sticky;
  top: 24px;
  overflow: hidden;
  border-radius: 32px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(255, 255, 255, 0.08);
}

.birthday-wishes__frame img {
  width: 100%;
  height: min(76svh, 840px);
  object-fit: cover;
}

.birthday-wishes__caption {
  position: absolute;
  inset: auto 20px 20px 20px;
  padding: 20px 22px;
  border-radius: 22px;
  background: linear-gradient(180deg, rgba(9, 11, 18, 0.18), rgba(9, 11, 18, 0.76));
  backdrop-filter: blur(16px);
}

.birthday-wishes__caption span {
  display: block;
  color: rgba(255, 255, 255, 0.62);
  font-size: 0.8rem;
  letter-spacing: 0.2em;
  text-transform: uppercase;
}

.birthday-wishes__caption strong {
  display: block;
  margin-top: 10px;
  font-size: clamp(1.1rem, 2.3vw, 1.55rem);
  line-height: 1.5;
}

.birthday-wishes__content {
  padding-top: 28px;
}

.birthday-wish {
  padding: 0 0 28px;
  margin-bottom: 28px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.1);
}

.birthday-wish:last-child {
  margin-bottom: 0;
}

.birthday-wish span {
  color: rgba(57, 215, 242, 0.72);
  font-size: 0.86rem;
  letter-spacing: 0.22em;
}

.birthday-wish h3 {
  margin: 18px 0 14px;
  font-family: "Noto Serif SC", "Songti SC", serif;
  font-size: clamp(1.8rem, 3vw, 3rem);
  line-height: 1.2;
}

.birthday-wish p {
  margin: 0;
  max-width: 38rem;
  color: rgba(234, 245, 255, 0.72);
  line-height: 1.9;
}

.birthday-finale {
  overflow: hidden;
  text-align: center;
}

.birthday-finale__actions {
  justify-content: center;
  margin-top: 32px;
}

.birthday-finale__signoff {
  margin: 34px 0 0;
  color: rgba(255, 255, 255, 0.58);
  font-family: "Cormorant Garamond", serif;
  font-size: clamp(1.8rem, 4vw, 2.6rem);
}

.birthday-finale__name {
  margin-top: 36px;
  color: rgba(255, 255, 255, 0.06);
  font-size: clamp(4rem, 16vw, 12rem);
  font-weight: 800;
  letter-spacing: 0.18em;
  line-height: 0.9;
  user-select: none;
}

@keyframes heroImageIn {
  from {
    opacity: 0;
    transform: scale(1.16);
  }

  to {
    opacity: 1;
    transform: scale(1.08);
  }
}

@keyframes heroCopyIn {
  from {
    opacity: 0;
    transform: translateY(28px);
  }

  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@keyframes drift {
  from {
    transform: translate3d(0, 0, 0) scale(1);
  }

  to {
    transform: translate3d(18px, -24px, 0) scale(1.08);
  }
}

@keyframes sparkle {
  0%,
  100% {
    opacity: 0.18;
    transform: scale(0.9);
  }

  40% {
    opacity: 1;
    transform: scale(1.45);
  }
}

@keyframes marquee {
  from {
    transform: translateX(0);
  }

  to {
    transform: translateX(-50%);
  }
}

@media (max-width: 1100px) {
  .birthday-pillars,
  .birthday-wishes {
    grid-template-columns: 1fr;
  }

  .birthday-pillar {
    padding-right: 0;
    padding-bottom: 18px;
    border-right: 0;
    border-bottom: 1px solid rgba(255, 255, 255, 0.1);
  }

  .birthday-pillar:last-child {
    border-bottom: 0;
  }

  .birthday-wishes__frame {
    position: relative;
    top: 0;
  }

  .birthday-wishes__frame img {
    height: min(72svh, 700px);
  }

  .birthday-wishes__content {
    padding-top: 0;
  }
}

@media (max-width: 820px) {
  .birthday-hero {
    padding-top: 22px;
  }

  .birthday-topbar {
    position: relative;
    inset: auto;
    padding-top: 0;
    margin-bottom: 72px;
  }

  .birthday-hero__inner {
    padding-top: 0;
  }

  .birthday-hero__signature {
    margin-left: 0;
    text-align: left;
  }

  .birthday-wishes__caption {
    inset: auto 14px 14px 14px;
    padding: 18px;
  }
}

@media (max-width: 640px) {
  .birthday-hero,
  .birthday-manifesto,
  .birthday-wishes,
  .birthday-finale {
    padding-left: 16px;
    padding-right: 16px;
  }

  .birthday-topbar {
    flex-direction: column;
    align-items: flex-start;
  }

  .birthday-topbar__action {
    width: 100%;
  }

  .birthday-hero h1 {
    max-width: none;
    font-size: clamp(3rem, 18vw, 4.4rem);
  }

  .birthday-hero__lead,
  .birthday-section-head__copy,
  .birthday-finale__copy,
  .birthday-wish p {
    font-size: 0.98rem;
  }

  .birthday-hero__actions,
  .birthday-finale__actions {
    display: grid;
    grid-template-columns: 1fr;
  }

  .birthday-button,
  .birthday-button--light,
  .birthday-link {
    width: 100%;
  }

  .birthday-wishes__frame {
    border-radius: 24px;
  }

  .birthday-wishes__frame img {
    height: 54svh;
  }
}

@media (prefers-reduced-motion: reduce) {
  .birthday-hero__visual img,
  .birthday-hero__inner,
  .birthday-hero__signature,
  .birthday-hero__glow,
  .birthday-hero__spark,
  .birthday-marquee__track {
    animation: none;
  }

  .birthday-topbar__action,
  .birthday-button,
  .birthday-button--light,
  .birthday-link {
    transition: none;
  }
}
</style>
