import React, { useState } from "react";
import { useTranslation } from 'react-i18next';
import styles from "../styles/simpleConfig.module.css";
import { BACKEND_URL } from "../config";

const SimpleConfig = ({ updateRevisions, setShowPremiumModal, setQuotaErrorMessage }) => {
    const { t } = useTranslation();
    const [curveName, setCurveName] = useState("");
    const [difficulty, setDifficulty] = useState("easy");
    const [loading, setLoading] = useState(false);

    const addMemoryCurve = async () => {
        const userId = sessionStorage.getItem("user_id");
        if (!userId) {
            alert(t('simpleConfig.messages.errors.login'));
            return;
        }

        let K = difficulty === "easy" ? 0.9 : 0.7;
        let C1 = difficulty === "easy" ? 4000 : 6000;
        let C2 = difficulty === "easy" ? 3 : 5;
        const step = 100;
        const synchroGoogleCalendar = false;

        const payload = {
            user_id: userId,
            revision_name: curveName,
            K,
            C1,
            C2,
            step,
            synchroGoogleCalendar
        };

        setLoading(true);

        try {
            const response = await fetch(`${BACKEND_URL}/add-memory-curve`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });

            const data = await response.json();
            if (response.ok) {
                alert(t('simpleConfig.messages.success'));
                setCurveName("");
                if (updateRevisions) {
                    updateRevisions();
                }
            } else {
                console.error("Backend error:", data);
                
                if (response.status === 403 && data.detail && data.detail.includes("Maximum number of memory curves reached")) {
                    setQuotaErrorMessage(data.detail);
                    setShowPremiumModal(true);
                } else {
                    alert(data.detail || t('simpleConfig.messages.errors.general'));
                }
            }
        } catch (error) {
            console.error("Error adding memory curve:", error);
            alert(t('simpleConfig.messages.errors.general'));
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className={styles.tabContent}>
            <h3>{t('simpleConfig.title')}</h3>
            <label className={styles.label}>{t('simpleConfig.form.name.label')}</label>
            <input 
                className={styles.input} 
                type="text" 
                value={curveName} 
                onChange={(e) => setCurveName(e.target.value)} 
                placeholder={t('simpleConfig.form.name.placeholder')}
                required 
            />

            <label className={styles.label}>{t('simpleConfig.form.difficulty.label')}</label>
            <select 
                className={styles.select} 
                value={difficulty} 
                onChange={(e) => setDifficulty(e.target.value)} 
                required
            >
                <option value="easy">{t('simpleConfig.form.difficulty.options.easy')}</option>
                <option value="hard">{t('simpleConfig.form.difficulty.options.hard')}</option>
            </select>

            <button className={styles.addButton} onClick={addMemoryCurve} disabled={loading}>
                {loading ? t('simpleConfig.buttons.adding') : t('simpleConfig.buttons.add')}
            </button>
        </div>
    );
};

export default SimpleConfig;
