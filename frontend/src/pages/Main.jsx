import styles from "../styles/main.module.css";
import PremiumHandler from "../components/PremiumHandler";
import SimpleConfig from "../components/SimpleConfig";
import AdvancedConfig from "../components/AdvancedConfig";

import React, { useState, useEffect } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { useTranslation } from 'react-i18next';
import { BACKEND_URL } from "../config";

const Main = () => {
    const [revisions, setRevisions] = useState([]);
    const [selectedRevision, setSelectedRevision] = useState("");
    const [activeTab, setActiveTab] = useState("simpleConfig"); 
    const [isPremium, setIsPremium] = useState(false);
    const [showPremiumModal, setShowPremiumModal] = useState(false);
    const [quotaErrorMessage, setQuotaErrorMessage] = useState("");
    const navigate = useNavigate();
    const location = useLocation();
    const { t } = useTranslation();

    useEffect(() => {
        document.title = "Memory Curve";

        const queryParams = new URLSearchParams(location.search);
        const urlUserId = queryParams.get("user_id");
        const calendarAuth = queryParams.get("calendar_auth");
        const errorReason = queryParams.get("reason");
        
        if (calendarAuth === "error") {
            navigate("/main", { replace: true });
            
            switch (errorReason) {
                case "token_exchange":
                    alert(t('main.calendar.errors.token'));
                    break;
                case "user_not_found":
                    alert(t('main.calendar.errors.userNotFound'));
                    sessionStorage.clear();
                    navigate("/login");
                    return;
                case "invalid_state":
                    alert(t('main.calendar.errors.sessionExpired'));
                    break;
                default:
                    alert(t('main.calendar.errors.unexpected'));
            }
            
            if (sessionStorage.getItem("calendar_auth_pending")) {
                sessionStorage.removeItem("calendar_auth_pending");
            }
        }
        
        else if (calendarAuth === "success") {
            navigate("/main", { replace: true });
            
            if (sessionStorage.getItem("calendar_auth_pending")) {
                sessionStorage.removeItem("calendar_auth_pending");
                alert(t('main.calendar.success'));
                
                const userId = sessionStorage.getItem("user_id");
                if (userId) {
                    fetch(`${BACKEND_URL}/user-revisions/${userId}`)
                        .then((response) => response.json())
                        .then((data) => setRevisions(data.revisions || []))
                        .catch((error) => console.error(t('main.errors.fetchError'), error));
                }
            }
        }
        
        if (urlUserId) {
            sessionStorage.setItem("user_id", urlUserId);
            navigate("/main", { replace: true });
        }

        const userId = sessionStorage.getItem("user_id");
        if (!userId) {
            alert(t('main.errors.login'));
            navigate("/login");
            return;
        }

        const fetchData = async () => {
            try {
                const responseRevisions = await fetch(`${BACKEND_URL}/user-revisions/${userId}`);
                const dataRevisions = await responseRevisions.json();

                if (dataRevisions.revisions) {
                    console.log("Revisions loaded:", dataRevisions.revisions);
                    setRevisions(dataRevisions.revisions);
                } else {
                    console.warn(t('main.errors.noRevisions'));
                }

                const responseUser = await fetch(`${BACKEND_URL}/user/${userId}`);
                const dataUser = await responseUser.json();
                
                if (dataUser.is_premium) {
                    sessionStorage.setItem("is_premium", "true");
                    setIsPremium(true);
                } else {
                    sessionStorage.setItem("is_premium", "false");
                    setIsPremium(false);
                }
            } catch (error) {
                console.error(t('main.errors.fetchError'), error);
            }
        };

        fetchData();
    }, [navigate, location, t]);

    const handleConsult = () => {
        if (!selectedRevision) {
            alert(t('main.errors.selectRevision'));
            return;
        }
        
        const userId = sessionStorage.getItem("user_id");
        navigate(`/curve?name=${encodeURIComponent(selectedRevision)}&user_id=${encodeURIComponent(userId)}`);
    };
    
    const updateRevisions = () => {
        const userId = sessionStorage.getItem("user_id");
    
        fetch(`${BACKEND_URL}/user-revisions/${userId}`)
            .then((response) => response.json())
            .then((data) => setRevisions(data.revisions || []))
            .catch((error) => console.error(t('main.errors.fetchError'), error));
    };

    return (
        <div className={styles.container}>
            <div className={styles.headerContainer}>
                <button 
                    className={styles.button} 
                    onClick={() => { sessionStorage.clear(); navigate("/login"); }}
                    style={{ position: 'absolute', left: 0, top: 15, width: 'auto' }}
                >
                    {t('main.logout')}
                </button>
                <h1 className={styles.title}>{t('main.title')}</h1>
            </div>

            <div className={styles.formGroup}>
                <h3>{t('main.existingCurve.title')}</h3>
                <select
                    value={selectedRevision}
                    onChange={(e) => setSelectedRevision(e.target.value)}
                    className={styles.select}
                >
                    <option value="">{t('main.existingCurve.select.placeholder')}</option>
                    {revisions.map((rev) => (
                        <option key={rev.name} value={rev.name}>
                            {rev.name}
                        </option>
                    ))}
                </select>
            </div>
            <button className={styles.button} onClick={handleConsult}>
                {t('main.existingCurve.button')}
            </button>

            <div className={styles.formGroup}>
                <h3>{t('main.newCurve.title')}</h3>

                <div className={styles.tabs}>
                    <div
                        className={`${styles.tab} ${activeTab === "simpleConfig" ? styles.active : ""}`}
                        onClick={() => setActiveTab("simpleConfig")}
                    >
                        {t('main.newCurve.tabs.simple')}
                    </div>
                    <div
                        className={`${styles.tab} ${activeTab === "advancedConfig" ? styles.active : ""}`}
                        onClick={() => {
                            const premiumStatus = sessionStorage.getItem("is_premium") === "true";
                        
                            if (premiumStatus) {
                                setActiveTab("advancedConfig");
                            } else {
                                setQuotaErrorMessage("");
                                setShowPremiumModal(true);
                            }
                        }}
                    >
                        {t('main.newCurve.tabs.advanced')}
                    </div>
                </div>

                <div className={`${styles.tabContent} ${activeTab === "simpleConfig" ? styles.active : ""}`}>
                    <SimpleConfig 
                        updateRevisions={updateRevisions} 
                        setShowPremiumModal={setShowPremiumModal}
                        setQuotaErrorMessage={setQuotaErrorMessage}
                    />
                </div>

                {activeTab === "advancedConfig" && isPremium && (
                    <div className={`${styles.tabContent} ${activeTab === "advancedConfig" ? styles.active : ""}`}>
                        <AdvancedConfig 
                            updateRevisions={updateRevisions}
                            setShowPremiumModal={setShowPremiumModal}
                            setQuotaErrorMessage={setQuotaErrorMessage}
                        />
                    </div>
                )}
            </div>

            <PremiumHandler 
                isPremium={isPremium} 
                setIsPremium={setIsPremium} 
                showModal={showPremiumModal} 
                setShowModal={setShowPremiumModal} 
                errorMessage={quotaErrorMessage}
            />
        </div>
    );
};

export default Main;
