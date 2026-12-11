/**
 * 유틸리티 함수 모음
 */

const utils = {
    /**
     * [8일차 RH-A] 서버 시각(UTC, 시간대 표기 없음)을 한국 시각 문자열로 바꾼다.
     * 예) "2026-12-09T07:51:49" → "2026. 12. 9. 오후 4:51:49"
     */
    formatDateTime(value) {
        if (!value) return '-';
        const hasZone = /(Z|[+-]\d{2}:?\d{2})$/.test(value);
        return new Date(hasZone ? value : `${value}Z`).toLocaleString('ko-KR', { timeZone: 'Asia/Seoul' });
    },

    /** [8일차 RH-A] 환자 성별 표시. DB 의 null(기존 환자)은 '미등록' */
    formatGender(value) {
        return ({ male: '남성', female: '여성' })[value] ?? '미등록';
    },

    /** [8일차 RH-A] innerHTML 에 넣는 사용자 입력값의 HTML 특수문자를 바꾼다. (XSS 차단) */
    escapeHtml(value) {
        return String(value ?? '')
            .replaceAll('&', '&amp;')
            .replaceAll('<', '&lt;')
            .replaceAll('>', '&gt;')
            .replaceAll('"', '&quot;')
            .replaceAll("'", '&#39;');
    },

    showAlert(message, type = 'info', title = '알림') {
        const modal = document.getElementById('alert-modal');
        const iconEl = document.getElementById('alert-modal-icon');
        const titleEl = document.getElementById('alert-modal-title');
        const messageEl = document.getElementById('alert-modal-message');
        const closeBtn = document.getElementById('alert-modal-close-btn');

        if (!modal) {
            alert(message);
            return;
        }

        titleEl.innerText = title;
        messageEl.innerText = message;
        
        // 아이콘 설정
        iconEl.className = 'modal-icon ' + type;
        if (type === 'error') iconEl.innerText = '⚠️';
        else if (type === 'success') iconEl.innerText = '✅';
        else iconEl.innerText = 'ℹ️';

        modal.classList.add('show');

        return new Promise((resolve) => {
            closeBtn.onclick = () => {
                modal.classList.remove('show');
                resolve();
            };
            // 모달 바깥 클릭 시 닫기
            modal.onclick = (e) => {
                if (e.target === modal) {
                    modal.classList.remove('show');
                    resolve();
                }
            };
        });
    },

    formatPhoneNumber(value) {
        if (!value) return value;
        const phoneNumber = value.replace(/[^\d]/g, '');
        const phoneNumberLength = phoneNumber.length;
        if (phoneNumberLength < 4) return phoneNumber;
        if (phoneNumberLength < 8) {
            return `${phoneNumber.slice(0, 3)}-${phoneNumber.slice(3)}`;
        }
        return `${phoneNumber.slice(0, 3)}-${phoneNumber.slice(3, 7)}-${phoneNumber.slice(7, 11)}`;
    },

    handlePhoneInput(e) {
        const formattedValue = this.formatPhoneNumber(e.target.value);
        e.target.value = formattedValue;
    },

    templatesCache: {},

    async loadTemplate(name) {
        if (this.templatesCache[name]) return this.templatesCache[name];
        const response = await fetch(`/static/templates/${name}.html`);
        const html = await response.text();
        this.templatesCache[name] = html;
        return html;
    }
};
