"""本地矢量心情天气，无外部图片请求，无自动动画。"""
from html import escape
import base64


def image_tag(svg, alt):
    # 用图片承载SVG，避免HTML净化器移除内联SVG节点。
    svg = svg.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ', 1)
    data = base64.b64encode(svg.encode('utf-8')).decode('ascii')
    return f'<img src="data:image/svg+xml;base64,{data}" alt="{escape(alt)}" style="width:100%;height:100%;object-fit:contain" />'

WEATHER = {
    '开心': ('晴天', '☀️', '#fff2ce'),
    '平静': ('微风', '🍃', '#e6f1e8'),
    '无聊': ('多云', '☁️', '#edf0f4'),
    '烦躁': ('雷雨', '⛈️', '#eee8f4'),
    '难过': ('小雨', '🌧️', '#e5eef6'),
    '担心': ('薄雾', '🌫️', '#efeee5'),
    '说不清': ('待发现', '🌈', '#f5eaf0'),
}


def weather_svg(emotion):
    sun = '<circle cx="178" cy="86" r="43" fill="#f1cc6b"/><g stroke="#e0b653" stroke-width="6" stroke-linecap="round"><path d="M178 25V13 M178 159v-12 M117 86h-12 M239 86h12 M135 43l-9-9 M221 129l9 9 M221 43l9-9 M135 129l-9 9"/></g>'
    cloud = '<path d="M71 138 C38 136 36 94 68 88 C74 43 139 37 159 79 C201 68 226 105 205 132 Q199 142 183 142 H71Z" fill="#fffefa" stroke="#839c9b" stroke-width="3"/>'
    rain = '<g stroke="#82a9c5" stroke-width="7" stroke-linecap="round"><path d="M79 162l-8 17 M115 166l-8 17 M151 162l-8 17 M185 163l-8 17"/></g>'
    wind = '<g fill="none" stroke="#83a891" stroke-width="6" stroke-linecap="round"><path d="M42 84h132q36 0 25-23q-9-16-26-4 M64 111h140q30 0 20 24 M46 139h90q30 0 23 18"/></g><path d="M68 49q32-27 54-2q-26 29-54 2" fill="#b1caa4"/>'
    art = {
        '开心': sun,
        '平静': wind,
        '无聊': cloud,
        '烦躁': cloud + '<path d="M133 144l-24 28h19l-9 29l37-41h-22l13-16" fill="#e0b764"/>',
        '难过': cloud + rain,
        '担心': cloud + '<g stroke="#aebdb4" stroke-width="7" stroke-linecap="round"><path d="M48 158h153 M66 176h151 M42 194h143"/></g>',
        '说不清': '<g fill="none" stroke-width="16"><path d="M51 157a80 80 0 01160 0" stroke="#dba1a6"/><path d="M68 157a63 63 0 01126 0" stroke="#ebc97e"/><path d="M85 157a46 46 0 0192 0" stroke="#9fbcaa"/></g>',
    }.get(emotion, sun + '<g transform="translate(-10 30) scale(.8)">' + cloud + '</g>')
    return f'<svg viewBox="0 0 270 225" role="img" aria-label="{escape(WEATHER.get(emotion, ("等待选择",))[0])}插画">{art}<ellipse cx="136" cy="212" rx="91" ry="6" fill="#698c7c" opacity=".08"/></svg>'


def scene_svg(kind):
    base = '<rect x="5" y="5" width="310" height="166" rx="24" fill="#f3f1e9"/><path d="M28 141h263" stroke="#d8ded3" stroke-width="3"/>'
    person = '<circle cx="94" cy="61" r="23" fill="#efceaa"/><path d="M66 139v-38q0-24 28-24t28 24v38" fill="#8fb6b0"/><path d="M79 55q16-26 34 1" fill="none" stroke="#7d6657" stroke-width="9" stroke-linecap="round"/>'
    objects = {
        '玩游戏时': '<g stroke="#677c73" stroke-width="2"><rect x="169" y="105" width="38" height="36" rx="5" fill="#e9bd75"/><rect x="211" y="105" width="38" height="36" rx="5" fill="#9cbacf"/><rect x="189" y="65" width="38" height="36" rx="5" fill="#b6c59b"/></g>',
        '周围有声音': '<path d="M177 90h21l27-24v69l-27-24h-21Z" fill="#9daec8"/><path d="M239 80q24 22 0 44 M251 65q39 35 0 74" stroke="#a5b8ad" stroke-width="5" fill="none" stroke-linecap="round"/>',
        '和别人相处': '<g transform="translate(120 0)"><circle cx="94" cy="61" r="23" fill="#e3bb96"/><path d="M66 139v-38q0-24 28-24t28 24v38" fill="#d8af93"/></g><path d="M135 40h40v25h-17l-9 8v-8h-14Z" fill="#fffefa" stroke="#95aaa0" stroke-width="2"/>',
        '计划有变化': '<rect x="171" y="49" width="85" height="90" rx="12" fill="#fffefa" stroke="#9cafa4" stroke-width="3"/><path d="M171 74h85 M191 41v17 M237 41v17" stroke="#9cafa4" stroke-width="4"/><path d="M188 102h49l-12-12 M237 102l-12 12" stroke="#c5a466" stroke-width="5" fill="none"/>',
    }.get(kind, '<path d="M180 91q18-43 43 0q30-5 22 26h-70q-23-20 5-26Z" fill="#d3dfd0"/><circle cx="225" cy="49" r="17" fill="#eccb7c"/>')
    return f'<svg viewBox="0 0 320 180" role="img" aria-label="{escape(kind)}情境插画">{base}{person}{objects}</svg>'
