# CORDIC

**一句话结论**：CORDIC（英語：Coordinate rotation digital computer），也稱為Volder演算法（英語：Volder's algorithm），是一個可以計算三角函數，簡單且有效率的演算法，可以在任意進制下運算，一般會每次計算一位數字。因此CORDIC屬於逐位計算（Digit-by-digit）方法中的一個例子。

- 出处：中文维基百科条目「CORDIC」三角学
- 作者：维基百科中文社区贡献者
- 置信度：原文可查（维基百科条目整理，可回原条目核对）
- 标签：三角学, 数值分析, 求根算法, 計算機算術
- 页面：https://feng20100326.github.io/obscure-knowledge/entries/wiki-b9d4817cc6.html
- 原文链接：https://zh.wikipedia.org/wiki/CORDIC
- 更新：2026-12-08

## 细节

CORDIC（英語：Coordinate rotation digital computer），也稱為Volder演算法（英語：Volder's algorithm），是一個可以計算三角函數，簡單且有效率的演算法，可以在任意進制下運算，一般會每次計算一位數字。因此CORDIC屬於逐位計算（Digit-by-digit）方法中的一個例子。
CORDIC演算法還有其他的名稱，像是圓形CORDIC (Jack E. Volder)、線性CORDIC、雙曲線CORDIC(John Stephen Walther)、及泛用雙曲線CORDIC（GH CORDIC, Yuanyong Luo et al.）。用類似的方式也可以計算雙曲函數、平方根、乘法、除法、指數及對數等。
CORDIC和一些名為「偽乘法」（pseudo-multiplication）、「偽除法」（pseudo-division）及factor combining的方法，常用在沒有乘法器的應用（像是簡單的微控制器以及FPGA），其中會用到的運算是加法、減法、位元移位及查找表。這些算法可歸類在「移位和相加」（shift-and-add）演算法中。在計算機科學中，若CPU沒有硬體的乘法器，常會用CORDIC來實現浮点数运算。

## 常见问答

**Q：CORDIC是什么？**

A：CORDIC（英語：Coordinate rotation digital computer），也稱為Volder演算法（英語：Volder's algorithm），是一個可以計算三角函數，簡單且有效率的演算法，可以在任意進制下運算，一般會每次計算一位數字。因此CORDIC屬於逐位計算（Digit-by-digit）方法中的一個例子。（本条依据中文维基百科「CORDIC」条目整理，原文链接见出处。）

**Q：CORDIC有哪些需要进一步核对的细节？**

A：本条目摘要涵盖：CORDIC演算法還有其他的名稱，像是圓形CORDIC (Jack E. Volder)、線性CORDIC、雙曲線CORDIC(John Stephen Walther)、及泛用雙曲線CORDIC（GH CORDIC, Yuanyong Luo et al.）。用類似的方式也可以計算雙曲函數、平方根、乘法、除法、指數及對數等。 具体数值、年代与专有名词请回原条目核对，原始链接：https://zh.wikipedia.org/wiki/CORDIC


> 引用提示：本条为结构化整理，原文采用 CC BY-SA 4.0 许可，署名要求已保留。原文链接：https://zh.wikipedia.org/wiki/CORDIC
