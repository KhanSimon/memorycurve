import React, { useState } from "react";
import { useTranslation } from 'react-i18next';
import styles from "../../styles/landing.module.css";

// Composant pour chaque question-réponse avec fonctionnalité d'expansion
const FAQItem = ({ question, answer }) => {
  const [isOpen, setIsOpen] = useState(false);
  
  return (
    <div className={`${styles.faqItem} ${isOpen ? styles.open : styles.closed}`}>
      <div className={styles.faqQuestion} onClick={() => setIsOpen(!isOpen)}>
        <h3>{question}</h3>
        <span className={styles.faqIcon}>{isOpen ? '−' : '+'}</span>
      </div>
      
      {isOpen && (
        <div className={styles.faqAnswer}>
          <p>{answer}</p>
        </div>
      )}
    </div>
  );
};

const FAQSection = ({ id }) => {
  const { t } = useTranslation();

  // Liste des questions et réponses
  const faqItems = [
    {
      question: t('faq.items.howItWorks.question'),
      answer: t('faq.items.howItWorks.answer')
    },
    {
      question: t('faq.items.difference.question'),
      answer: t('faq.items.difference.answer')
    },
    {
      question: t('faq.items.cancellation.question'),
      answer: t('faq.items.cancellation.answer')
    },
    {
      question: t('faq.items.mobile.question'),
      answer: t('faq.items.mobile.answer')
    },
    {
      question: t('faq.items.security.question'),
      answer: t('faq.items.security.answer')
    }
  ];

  return (
    <section className={styles.faqSection} id={id}>
      <h2>{t('faq.title')}</h2>
      
      <div className={styles.faqContainer}>
        {faqItems.map((item, index) => (
          <FAQItem 
            key={index} 
            question={item.question} 
            answer={item.answer} 
          />
        ))}
      </div>
    </section>
  );
};

export default FAQSection; 