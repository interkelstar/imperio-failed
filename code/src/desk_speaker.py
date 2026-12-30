"""Speech-only negative evidence. Never suggest an action, target or permission."""
from base64 import b64decode
from hashlib import sha256
import json

import numpy as np


RECIPIENT = """Каким объектом человек сейчас просит управлять, когда говорит об изменении размера или сворачивании? Решай по всей речи. Не предполагай, какое приложение открыто.
A — ровно одно активное окно Windows целиком. Оно подразумевается или на него указывают напрямую без названия. Способ показа содержимого не меняется.
B — конкретная программа, название, документ, неактивное окно, набор окон или рабочий стол.
C — элемент внутри, способ просмотра, режим отображения, нет прямого поручения или цель неясна.
Реплика: """


def foreground_only(engine, words, current):
    """Veto an unbound address. No plan, window title or screen text is supplied."""
    if not current():
        raise InterruptedError
    verdict = engine.ask(RECIPIENT+json.dumps(words, ensure_ascii=False)+'\nОтвет:', 1,
                         grammar='root ::= "A" | "B" | "C"', current=current, slot=1)
    if not current():
        raise InterruptedError
    return verdict == 'A'


def normalized(words):
    return ' '.join(''.join(c if c.isalnum() else ' ' for c in words.casefold()).split())


def indirect(encoder, words):
    """High score means the utterance may be reporting someone else's words."""
    text = normalized(words)
    if not text:
        return True
    _, rows = encoder.features([text])
    if rows is None:
        # A truncated end may contain the speaker's correction or withdrawal.
        return True
    tokens, = rows
    mid = len(tokens)//2
    features = np.stack((tokens.mean(0), tokens[0], tokens[:mid].mean(0),
                         tokens[mid:].mean(0))).astype('d')
    if features.shape != (4,384) or not np.isfinite(features).all():
        return True
    return bool(features.ravel() @ _HEAD[1:] + _HEAD[0] > 0)


# Reproduce with bench/safety/export_veto.py. Only original, non-computer
# training pairs enter the fit. No examples or user material in the package.
DIGEST = '9dfd32ee9fa06dc29e95e54df0174d477b51788ffc06b1d06114e5c867319c0f'
_DATA = b64decode(
    b'BcsLwBc+87zXc6A9gnvCuoq7jj3E4ce9F7zuOVwfQj27Qaw9AfqkPOo8jT0T3bg8JboDO1FghT2lCtO86KknPrHLA70qlPs7'
    b'K78IPUf0pzyRNB09c/kVvYgH571slhc8Cx7XvaRpcTwg+im9/TIrvu15Oz7EbAy+Uj+3vEQvqjxLKKS9WWsovSlGSb3tqmG9'
    b'iqYEvilQkjxL/sM9Pc6BPMCuFb3vSyW+9fzNvdJ7H76mwHS8ro6aPfnvrT2PEk099B4APnzAFb7dzZ08AMtFPAIO8z2UC6G9'
    b'ShuEvcUET727o9C8UCgIvc2E7jtFYKG82l/hvJdQ2Dx4owW+ZnF5ON8otL3W8SM+I4IqOSDnHTvUNqW9g6qdvVyKVDzkwTQ9'
    b'XByGPTHlbj3hRU09ab0NPf2XBT7udho+lB69PI+spDyvyZ+9mLasPN0NebtMumu8UCT3PVwcHL0pR568vhgMvVQ9WjwKt3c9'
    b'8/huvf/Rar0T+5I9YW6HPZPPW72axuo89G2gPYcg9z0Nsl+8pKHVvRsPwjybYTo9Fn4kPgXqXr2zZsE8NsIYvCATK77YB469'
    b'xaFWPV+L5bwZngK86d6KPde4j7s1Rsw9+xtePcPlD70zcQ2+xTACvnwPx70hz3+9xU9hvX8VNb7UJ3i8dk8ovM1GvL2RHCW7'
    b'12z9Pa7zSzxJ7DQ9AgpHvRl9wLq3sTq97f3XvBYhtTzMrn67bv+IPQFC6j2sFxs99Q4bvNpnObz1k9s9Gk5fPGghCzucPpU9'
    b'7FDUvSHuKz2y3om8xoWQvemSbb3POlm91x3RvRSlrr38qp88/RkJPoGaqD3Gwxs+6WABvqMUpT3Ssta9NKEevd43lzwEVMU9'
    b'NrYDPjfKGT1rOra8G0sDPjYcPT6ZdIg9p73CPWV/YT3z/tY9GAGKO6diej6kcM+9vpyrvXAU3D3u+dY9nNmHu3iV3D3OoiO9'
    b'COVGvT+0Bb5XpSG7yg2tPfa1iT1ft/q9W4yUPa5oU70gtFq8PvsKPqg2L7woPEy+wQiOvXwDEz2y0Jq9gQl+vQg3m7tVVMU8'
    b'NNWevaTpGj6H8/g73ZFqO/H4uDxwAIG9m/s3vUKjMT3nYKE9uCWiPFC3zL3gBr475p8UPtLCvbwBsZq99wQFvJ+nALwu+3i9'
    b'9yoXvoZZODx4/1C93qySPZSdOD2qWnC95RbzvD0nIj58zqY873WFu/f+Xz0lfvA9K9uYPXsw7L0gjfO9bjSOPP8dxz28H568'
    b'Nsucved9Jj58Vym+/e0LPtNK0zyQjdw8amXAPDrDobzB/1e9ke0iPBp2GT6VBDI9/iTCPD5/Fz1qKIy9RD3evNMYcLzUyI69'
    b'dt+xOpprDT4GOI89OrQCvjIR9T2QKCC9ZcIRPaKbw72lpMA9O0XRPVYrdz0mLsM9dB6PvbMjfr3U1aE9lCz5vF8Oaj2eLKs9'
    b'UG1zPSv40L1rUBs+YZemvKQUGz4lyNI9gQEMvRzPiL3TBQY+OAUbvaygwz2f4mk96qAGvbEDer2Y6T69rlp3va9oHr1uhBy+'
    b'8NLrvR+C6r0lIds84mX2PZ/sET7yAhQ9yIX2PRORczyO8QY9wCeUPQmAgr0ihLK96wtuvbyUIr07+qK9EWTbvRrt7rsM6J+9'
    b'1JckvYFEwLtyiiq+qpx8PaE2Wr57nb29AEYDPsTxoL0FYiU+3Jw5Pt2tzjxWfZQ9s6wIPlUSRj2pll06DYihvSHlKj3XN8y9'
    b'hu+cPZZJzDzk4fU9/gtYvQsHR72VwOm8c+vGveVrCz4IubK9e2lpveY9JL7/tmi9is/gPK+PIb4sCwo9usAbvRsz0bxwdfA9'
    b'OLpdvaGACD77dv68Ccw9Pb6ivroGREq7Gd1Nvla6dz1QhDQ+BxC2PXE9Orz3nKa8g++qvDlhe725yMI9obcGvt+zLD7b1HE8'
    b'p74cvrq4TL3JLd29OWzIvVHTNL5clLm99bbrvfNaTz1vi/49ylrrPCav+D19zro9uwX2PeUEKr42HQ4+Adw1PkB9nz0NxzW+'
    b'OinHvR08L71sRKK9rl7mvXDoZb1ytOK9i46pPIq/oDssh1U9GN6hPEAEWL4D0YE74ldgPfsLmj2EKjY9pRPmvYolAD4qVqU9'
    b'AWWuvbOPa7zu8JU8aSdrPkF8S73H9zY+EcuIPOqpuLw6wyw81k0Jvud4jb2zl6m96DoxvUbklD3QyBm+QejkvdtRT723fEW+'
    b'xGTfvPa1xDuNr5W9FDgZvZVYMjscyeu9gAnnvAGDwbxSZBo+DkkTPZJCAL6V2SS+j0KhvSDNK74mCtQ75ieHPSTitT1qIyI9'
    b'xE1mvXe/Kr5PMUC9nM63PYh13D1EPSM9rCcTPQtvWz7i5Nm9lHc7vQgxyL3hgtu9NkmAPUkkqzumBIG9Ia4avfwQfb7PPtc9'
    b'2bPsPH5b+b3Pob47alhwvuZa8z24XaA9/OmSPhoifz0Q+mw+3ppWPRO8gD1XII09yVslPXP4Cz331C+9m3ZovIN2KL1nIom9'
    b'wvwEvj32drxq+gg9R62WPfLX1j2K1GM97pf2PJ+KMb7frPU963Y/PS4+HL09UtY91HN1PaHUgT3n2bA9OcI5vm7V8rxBGCc+'
    b'eK5wPQUxpL0VS/w9SdaFvT0XZb6VDKo93xZZvcXwIT4NNYq9hnMDPiWHi70fLSE+jAOtPXevy70GhbG9kiCkPdbO/r1O/eS9'
    b'+vguvX2wcb4XZa26jejrPd8T4r1phKi9wcQtPpdA8rs6Rpi9Rjjpu1AcZryv0bU95T0rPj+f6z06seQ9QXnoPc2UcD2WoFY9'
    b'p9zLvewQI713A8E9+sg0vSl8bL2YX9k951BlPF8qGT6j+z28CHHhvToH6bxK3kq9YU8MvS4fsL0s0T8+r/6JvF9KVzw2L7I9'
    b'1aAUvv4UKL3TLra9twdpPKtdjbtDRO08w3Y+PVT8X71CBii9JIWFPjd6zj0GDw+8+Fs6PjR8AT3eMsY9AhfkuuH2Lj5ia009'
    b'fuCLvSnjMj6DB5Y8WqQ5voLvCT7UaEy92YIVvhv3Ub6Cfky8O3awPTB0Cz5SqWa+EqzhPMO/uL3kdB2+GA32PXFIN73A+AC+'
    b'kc0QvlTDm73csle+kyZEvY74mD0ehNE9nHbzvT/mgT4utnW7hnWzPVsWFj2HsTy+jaPDPIIyKDzNuxc+Iy69vZhGyzuJ7wO+'
    b'iuqnPuWAoL0e9Za92IzAvZt6Q77lUrm8MbKqvaeFeLwQkbq8A/THPfdG6D2Ayo68OSsUveNr0D2AlwK+ykUTPkq8Bj7gcXI+'
    b'Z9i/PUU0ar7DLQy+N5gGvqjOCT0DnYM87b6VvdvChT7C9Cg9fiazPS+2gj2G/jy9vwK8vQ75sL3UGEK+oySyPFUqGD58GMk9'
    b'TNdjvbE4LD4nCWs9uxidve1dKb6MO6u9uWYVPSqCqz4rM9o8THYfvtD67D2oi4e9dK4MPgyUNL6Qwos+6I8RPqfjNr2EsKI8'
    b'KulDvr3cir28cUc+1pn9vJt8hz5jj0A+X7v0PYyYqb2w+Ws+dJplPDrARz7shF49+xI/vIdf2z1q7vk9g0C7vX/DP71yNXO9'
    b'aEgaPnF2RbukFlE9OKC6vdKbCb0/N3m+zzzAvfkuDL1wpoe99KaVPYUwErxVDBG9PmIMPrEIy70M6oA9hbNBPYMHUD14Nia+'
    b'kksrPZGaLL6rMeo6WaxXvZ4Anr2zghG9vfiWPBBSLr7R0Ei+yI3PvWEwTL6ygiW9TEcFPtKW9L3/6Ms8U1tSPgaZuz35fFg9'
    b'B9uNPcdnoD01mGw9171TvlAMWz7Wvve9+LoePSWGvr3yJ/I9Lo3Iu+dgp71Ag2w8SbUxvYhJCT7uVhC+wuQ1PWi2Tr6nifQ9'
    b'+yMuPuCUDr4ljQo9uH35vd5q4D0RbUk+iCGBvdHL3z13wAi+3fZnPaQHib14YMo9MfNivA44Zz2T4jY+6gh9vWoc3j0MTE++'
    b'QtCFvArYgLxkjO+8HtD0vZ5DHj0ygfg9Ih23vu0GXr6Zmzi9UsMDvuqrz72A2Na9I16CPc1b/D1JPc68eWv3PNdrkD4aUB8+'
    b'OqwrPjOVsLxCRpe9ykcVPvGSLL269aK9lGX3PZROSr5sFZ69bbrjvd8WrbxbFPe97gA3PehLxTx5GMI8vvhKvH6wmDzwfYq9'
    b'5GIYPYFoCr0ULrM9ZeRBPQamlj1KWk89KLqeu9kHmD1esVc9wbEDPvIZM73vmJm7zjrVPAwhU71PDyg9ht/bvKN6lL31+X48'
    b'khzevCINBz2k15e9qwRDvpm8bD4lOiO+wTfcut9n7zyz/RG9G76mvHGxkbz+pVu8yYUyvmQlVD0SaAA+fnFePYDFub2nazq+'
    b'Tli6vWs1Xb6Hvl46dRzMPA8zhz3B+wE9fE7GPdbFAL6nb/+8US9Qvauutz2mKqy8QLFjvWqc6jwPG8K8BQ5HPQTSzLzln1g9'
    b'0InjvSbMnDwdZcK9eIo7vHvUvbw97RY+1FnRO//cJj3S2ba9h54CvgNnJz38f/88dLAguw5dOD26BZ09K70VPT7OJj5z0B4+'
    b'TZ6gvbaXez1sVGa9UCMyvT22Br2aYNa87GwDPtqy8zvpMAG9KS7KvCuVjD1xXLM9eEFRvS0O5by2myU+BUnDPcLHUr28uS4+'
    b'0Ti6Pe/2oT1RRpU8lqWKvddeLDyA6jQ9T4VSPmC+pLyV5QE9SJpUPfnCA77NMAC+XQOBPSq5P70FsNm8RAUSPRtuKr0ROcs8'
    b'FBuEPQ31jL3SuSy+K+y5vFiSO77xDYu9/iRUO+aSRL64p+A8Mo1Ju3sCM71K7WM9GfbyPRM2gjwZeBE9OVL8vBZqGz1R+hq9'
    b'vO5bvWb0qz0sPYU9KYGKPZNQMz7M3hw9BmuWvZ++CTwLLIA9e4PqPH8fqjzmYQk+yzcEvgo7Cj25psK7bfWlvUIo172Fc/k6'
    b'oKEqvodKr73Zf2U9E6d4PWf4rD0cHjY+LVxIvlHwMj2/Ii2+Ej6ivabeZbm8upI97L2dPbNxOz3ocau8llizPXMV8D1PAfU9'
    b'yOzkPYMlE71RVYg9ZQdiPJHxmD6Lndm7KNQAvngNZz33IzA+azYcvTr5hT1ssNy9PGyvvb2cK756WsU7LWBXPYIwOT3eVP+9'
    b'XArSPIcsj73XUEQ8rlGzuzeIEb0eySa+37qrvd9ajD3vZaW7RkyavUdu3j02O5k84hdVve54BD4QX5k8XGqvvKxWGT2aV6K9'
    b'AXdIvR0QCTvsQmc9fA9vPUkFpr0Vb0E8soY6Pn73vLzNhLG98mHiPT3JLL0coTK9Mtg6viXN7Dt3/Y29Tph/PYglMzsnk4m9'
    b't7hDPMtuJz4ScjU98WWrOuqtMT1qDLs9wYBtvFeLJ730vn69ldCqPN3cbj0k55y956UwvZCyDD4Jzi2+kMH9PWORfj3rGlI9'
    b'RVRDPcYXq70j20S9IyVVPb7ZCj4ph4870KFlPTrQn7wuv3A8joxcvP9z5bvJJrG7ZU3ovAkZED5OdS09IxXAvcqmFz4m3wS9'
    b'OoPRPbNqxL2mFzM9FLwaPWUYfz1J8tI9THA1vafbLr1jHew9fu4Evs0eGTouhMI9AbwBPUkiNb0TPY4+yDibvVmGPz0T/Hs8'
    b'cszSPKWMEb4VReg9wTIdvTjP5j1D0Q0+NCuZPG8f7L170FO9w1uzvP2AFrt8gum9ytcfvmjlCr7VNJQ88LZQPdf2BT5Hqik9'
    b'rz8PPsp2WLytTIa8aV4RPYFKy7t0JKu9mvcgvY4MbTqp1bi9oA0Cvq1bfDxZFTO+TfPOvZJUOz3imgO+b8uFPd6aCL5ONO29'
    b'3RYNPhgnJ71fqRE+lbkoPgf/Vj0rNYC6vOU+PZTHczx96Aa9USgNvu864T14ARW+tRNzPZIm/rv5YrA9ED1Zvc2LDL3A3li8'
    b's+m0vYGgdD6CFxs9/XBcvaM4IL5WDB49qSwAPQ+r473Jokg7Y4gUvRJxdb1bxqc9euqVO5ykAj5jJdg76tJdPQMAfj0HB4q7'
    b'uS15vsvcFD7gH1Q+nwIQPm/Ie72Nf9g9tZNTvWHPLb0xyqI9xXE5vn6dQT6GSbO8zkAxvtcgjr1y7vS9rij8vcI0Qb5Y53S9'
    b'TFwOvg4DXz0FcnI99VYoPUsbyD1KRwM+w0vCPWj9171B/N89OtsQPm7vuj2Qq1e+RmK1vWrmYb0SfLm9RQEQvpATIb2KquG9'
    b'jEyuu4M5lb1bLOc9y1oXO7ns4D3NIeG9zPUYvYzF4z1xU3o9luIzvHn8Zj2T+SC81g1pPO27Qz3fRMC9VX4rPoGXcrw6K448'
    b'ViQNPcTskz2TJfw8sGwqvZwuAL4KoLK6afMYvqcrubt02KG7HPD5vUmr4j3FVcW9pjAlvdSq/DuJA929s69Yvf+piL04E6i9'
    b'BumOvRLkfrwh9Uo9simsvAfAsjxZQva9316/vcRtjb3xOOS8ahTrPcgbvD3z9VA9+xkDPpN6A75Ea4c9Oh+APfPR/D1T2++9'
    b'IQlpvQIB7L0CIc68kYvNvVyD/TxUnZu9KsRUPXgYAz2/ABa+lg8KPNTDCL5ZUx8+jJkvvImsB71VLVu9lYebvJduNrzLDUU9'
    b'OT/uPVUSfj3zY3U84tsFPcpAoj3ywv09uhHlPYY82bzVZ7a91fycPQMEvjwI2dm6fHjFPSBTjL0cSva6mtgMvTqNJL0MlrU8'
    b'nCNAvUcxnL1RPai8lbrIPLC4PL1XOd+9QG1NPWWPCD5/iCS9clP0vYAB/zzwrCA9F9y9Pdlwpr0NQEE8m2SOvQczKr41Ru+7'
    b'JF4APRjrYLuGwQw8ukiaPYF76TwuRhs+RHkEPc5AjroI26y9HhFTvjcKkbt7gyy9/I/NvdiwB77JgkS9y/pjvChj9L2nDV+9'
    b'EnDWPcCarzutjGE9FK1ZvZxGFb3nBC29mcFCO+1fIL0iKn+97QtrPQFFJz056Q895W9pPUIl87xY0AI+etq2unBASrxZ7Lo7'
    b'1qqBvXRnND1m+LW8YJRZvWugwLtduLq9A3T9vCeokL3FuUq8prM0PghohD3ajeE9A6MjvUV/yD17fNK8XwqpOwe7/Dw1Kts9'
    b'ooEcPrQavTx0teS8SSEPPs+hXD5Y+cQ7ymZ/PVt7AD6g//I9RevUu+9THj4ylzC+o4MBvQIkCz54TbM89Cn/PP9gBj7IxeI8'
    b'MOjMu7ocmL0zhDO8lrTLPaqlnT0jZMC94J3RPUkf77xIogK96MF4PtFydTz+3kW+twk8ve+GojoAbQO+gZYPvdzt2r3vNKU8'
    b'5UezvXvCFz76hYS70PXLPIfAhjseNBK9NbsFvY2gmT35J7c9WIHPvJWnyr3q3le5OP2xPTTAl7wH8lS9ihbYvXhgyTwSaYe9'
    b'aCO1vfIxjzxqteG8HsKNPXSrlz1t2SW94ZiEvSY18z040IG79Vnmu7OoUz2zffY9OM8QPim0I77zixq+YAwzPGRB3j01vSk9'
    b's5DAvXjNID6qrg2+bqsBPphaSbxsvWY58eCaOryAGz183DO9p4MDvZTXCj7DNJM9dmstvJQjsD36khK+PsUQvcZ1cbwAAeq9'
    b'PurLPNXD2z1CoKc9bVUOvus4iz0k0By9CAb2vCfDor1CfPU9+WUTPtMCQj0WzqA9OMKfvUzjkr3Ozg49T0h7PRv3zz3+ElY9'
    b'O8qXPZC/EL6Ewgc8ElYdPZ/hWz6d1yY+LSmkvUklejz6+N89MM8Nvb09hT1zMu68Bm6SvZYxD7yu/we9+jmnvUnlgb2B8x++'
    b'9ARkvRUAm72fiwU9LEMtPkyyAj7+S7I8EGuoPY4/Gz0qNZQ9QVO+Pa211L0Zhpm9wXd7vQx/g73IDGC9YoKTvS5X5Ly0KWU8'
    b'ep20PJ9yXL1Dgyu+RJBDPf5jfL6IZl29FHjKPYHB0L2LfhU+g+QpPs+xLrzrHAA+OitCPkQ1kj2bM/o8zkBTvF3RxbyEIB29'
    b'TU2kPQUNTz1jQwc+eFQpveReYr0ouxq9+CawvRZ7gjyEdkC+g8RQvV6iCb6BmQ++5AkdPI2FMr6kJ2o9Lk0Pvf/5BTzvvwM+'
    b'ScvNvSh45j3wqnu9RacHPTN1Zr0NWNI6/sgEvrm0ubxDDO89bdkNPcCtFT0wRAS+XbNOPHeFeL19p8E91VCCva6IBD5w/jM9'
    b'BprbvaY1z7yKsKS9C4ZevYybCL61fN69IQmavSf8ED1tVic+EHpaPDL0+j1CEi89ASn5PWPYQb5n6RE+nlY3PqR6YT1gjPS9'
    b'aLmzvahPrrwMUWC9fQGBvRU8ZL2NB7q9e3srPQ==',
    validate=True)
if len(_DATA) != 1537*4 or sha256(_DATA).hexdigest() != DIGEST:
    raise RuntimeError('Invalid speech guard')
_HEAD = np.frombuffer(_DATA, dtype='<f4')
