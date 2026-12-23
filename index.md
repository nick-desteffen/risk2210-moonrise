---
layout: page
title: "Risk 2210 A.D. Expansions"
permalink: /
---

{% for group in site.data.expansions %}
## {{ group.name }}
{% for item in group.items %}
- [{{ item.title }}](/expansions/{{ item.slug }}){% endfor %}
{% endfor %}
